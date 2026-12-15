# Scarlet/Violet first wild encounter; isolated QA, real wild capture path.
module PaldeaOpeningCapture
  A=PaldeaOpeningStarter
  F=PaldeaOpeningFarewell
  MAP=8028
  NPC="Paldea: Nemona catching tutorial [QA]".freeze
  SPECIES=:LECHONK
  LEVEL=3
  MOVES=[:TACKLE,:TAILWHIP].freeze
  BALL=:POKEBALL
  READY="poco_tutorial_initial_balls".freeze
  CAUGHT="poco_tutorial_caught".freeze
  DONE="poco_tutorial_completed".freeze

  def self.finished?(global)
    rows=A.current_state(global)
    F.finished?(global) && rows[READY]==true && rows[CAUGHT]==true && rows[DONE]==true
  end

  def self.grant(bag,count)
    before=bag.quantity(BALL)
    return false unless bag.can_add?(BALL,count)
    pockets=bag.pockets
    copy=Marshal.load(Marshal.dump(pockets))
    ok=bag.add_all(BALL,count) && bag.quantity(BALL)==before+count
    pockets.replace(copy) unless ok
    ok
  rescue StandardError
    pockets.replace(copy) if pockets && copy
    false
  end

  def self.mark(global,key)
    global.instance_variable_set(A::STORE,A.current_state(global).merge(key=>true).freeze)
  end

  def self.run(global:,bag:,map:,event:,id:,battle:,announce:,recover:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NPC)
    return :farewell_required unless F.finished?(global)
    return :already_done if finished?(global)
    return :busy if @running
    @running=true
    begin
      rows=A.current_state(global)
      unless rows[READY]==true
        return :initial_bag_full unless grant(bag,5)
        mark(global,READY)
        announce.call(:initial)
      end
      unless A.current_state(global)[CAUGHT]==true
        # QA retry support for an unsuccessful catch, without another five-ball gift.
        if bag.quantity(BALL)==0
          return :initial_bag_full unless grant(bag,1)
          announce.call(:retry_ball)
        end
        result=battle.call
        unless result==4
          recover.call if result==2
          return :retry
        end
        mark(global,CAUGHT)
      end
      return :extra_bag_full unless grant(bag,10)
      mark(global,DONE)
      :done
    ensure
      @running=false
    end
  end

  def self.native_battle
    return nil if BattleCreationHelperMethods.skip_battle?
    return nil unless GameData::Species.exists?(SPECIES) && $player.party.any?(&:able?)
    return nil unless MOVES.all? { |id| GameData::Move.exists?(id) }
    # This tutorial owns one authored Lechonk. The general donor can give
    # TM/endgame moves to level-three encounters; do not change species data.
    pokemon=Pokemon.new(SPECIES,LEVEL)
    pokemon.moves.replace(MOVES.map { |id| Pokemon::Move.new(id) })
    pokemon.record_first_moves if pokemon.respond_to?(:record_first_moves)
    setBattleRule("single")
    setBattleRule("canLose")
    setBattleRule("cannotRun")
    setBattleRule("noPartner")
    setBattleRule("outcomeVar",0)
    # Design exception for this one story tutorial: the pinned donor's
    # normal catch loop performs one shake where a catch requires four.
    # Use DBK's per-battle rule, not the demo rule that skips storage.
    # A real Poké Ball and a real native outcome are still required.
    setBattleRule("alwaysCapture")
    WildBattle.start_core(pokemon)
  end

  def self.on_interact(id,event)
    result=run(global:$PokemonGlobal,bag:$bag,map:$game_map,event:event,id:id,battle:method(:native_battle),
      recover: -> { $player.party.each(&:heal) },
      announce: ->(cue) {
        pbMessage(cue==:initial ?
          "Nemona: Aqui estão cinco Poké Bolas! Enfraqueça o Lechonk e escolha uma Poké Bola na Bolsa." :
          "Nemona: Você ficou sem Poké Bolas. Use esta para tentar de novo.")
      })
    case result
    when :done
      pbMessage("Nemona: Boa captura! Leve mais dez Poké Bolas. A gente se encontra no farol!")
    when :retry
      pbMessage("Nemona: Vamos tentar de novo? Fale comigo quando estiver pronto.")
    when :initial_bag_full,:extra_bag_full
      pbMessage("Nemona: Abra espaço na Bolsa e fale comigo. Guardei suas Poké Bolas.")
    end
    result
  end
end
