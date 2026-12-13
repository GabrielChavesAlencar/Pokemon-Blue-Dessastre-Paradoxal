# Scene contact battle for signed Route 1 visible wilds. Stock chosen-species,
# Repel, abilities and WildBattle remain responsible for battle semantics.
module BlueGalarRoute1VisibleBattle
  def self.bind(step_for:)
    step_for.is_a?(Proc) ? Contact.new(step_for) : nil
  end

  class Contact
    def initialize(step_for)
      @step_for=step_for
    end

    def prepare(receipt,row)
      @pending=nil
      return false unless receipt.is_a?(Hash)&&row.is_a?(Hash)
      step=@step_for.call(receipt)
      return false unless signed_step?(step) && receipt[:native_actor].equal?(row[:native])
      ticket=row[:token]
      return false unless ticket[:map].equal?($game_map)&&ticket[:player].equal?($player)&&
        ticket[:actor]==receipt[:actor_id]&&ticket[:at]==step[:to]
      return false unless $PokemonEncounters&&$game_temp&&!$game_temp.in_battle&&
        $game_temp.battle_rules.empty?&&$game_temp.encounter_type.nil?&&$player.able_pokemon_count>0
      base=[ticket[:species],ticket[:level]].freeze
      selected=base.dup
      begin
        $game_temp.encounter_type=:Land
        EventHandlers.trigger(:on_wild_species_chosen,selected)
        # Do not launch a substituted species against the visible actor.
        return false unless selected.size==2&&selected[0]==base[0]&&selected[1].is_a?(Integer)&&
          selected[1]>0&&$PokemonEncounters.allow_encounter?(selected,step[:repel])&&signed_step?(step)
      ensure
        $game_temp.encounter_type=nil
      end
      @pending={receipt:receipt,scope:row[:scope],step:step,source:base,
                encounter:selected.freeze}.freeze
      true
    end

    def battle(source,scope,receipt)
      proof=@pending
      @pending=nil
      return false unless proof && proof[:receipt].equal?(receipt)&&proof[:scope]==scope&&
        proof[:source]==source&&@step_for.call(receipt).equal?(proof[:step])&&signed_step?(proof[:step])&&
        $game_temp&&!$game_temp.in_battle&&$game_temp.battle_rules.empty?&&$game_temp.encounter_type.nil?
      temp=$game_temp
      prior_single=temp.force_single_battle
      temp.force_single_battle=true
      temp.encounter_type=:Land
      # Do not offer another battle on this same step if the native result
      # was a loss/draw; its return value is not a "started" predicate.
      verdict=WildBattle.start(proof[:encounter].dup,can_override:true)
      return false unless [true,false].include?(verdict)
      temp.encounter_triggered=true
      true
    ensure
      if temp
        temp.force_single_battle=prior_single
        temp.encounter_type=nil
      end
    end

    private
    def signed_step?(s)
      return false unless s.is_a?(Hash)&&s.frozen?&&$game_map&&$game_map.map_id==7011&&
        s[:map].equal?($game_map)&&s[:actor].equal?($game_player)&&s[:trainer].equal?($player)&&
        s[:meta].equal?($PokemonGlobal)&&[true,false].include?(s[:repel])
      a,b=s.values_at(:from,:to)
      BlueGalarRoute1EncounterSource.point?(a)&&BlueGalarRoute1EncounterSource.point?(b)&&
        (a[0]-b[0]).abs+(a[1]-b[1]).abs==1&&[$game_player.x,$game_player.y]==b
    end
  end
  private_constant :Contact
end
