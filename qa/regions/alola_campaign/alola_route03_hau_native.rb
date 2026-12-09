# Second distinct Hau proof. Same map and role as the USUM contact; QA only.
module AlolaRoute03HauQA
  MARK="ALOLA_AL01BF_NATIVE_ROUTE03_HAU_AFTER_NEBBY_OK"
  AT=[6012,35,1].freeze
  MEADOW=[6036,40,14].freeze
  FORK=[6012,9,14].freeze
  TYPE=:ALOLAN_USUM_HAU
  PICKS={"Dulse"=>:ROWLET,"Soliera"=>:LITTEN}.freeze
  LEADS={ROWLET: :POPPLIO,LITTEN: :ROWLET,POPPLIO: :LITTEN}.freeze
  ID=994
  CALLBACK=:blue_alola_hau_route03_qa

  def self.need(ok,why)
    AlolaReconContactQA.need(ok,"R03 Hau: #{why}")
  end
  def self.watch(w,actor)
    need(@w.nil? && @actor.nil?,"nested action")
    @w,@actor=w,actor
    begin
      yield
    ensure
      @w=@actor=nil
    end
  end
  def self.heard
    need(@w && @actor && @w.position==AT && $game_player.direction==4 &&
      pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(@actor) &&
      $game_map.events[ID].equal?(@actor),"foreign contact")
    @w.hau_heard
  end

  class Duel < AlolaReconBattleQA::Duel
    def initialize(starter,variant)
      @starter=starter
      @commands=0
      @opponent=NPCTrainer.new("Hau",TYPE,variant)
      @opponent.lose_text="Fim do teste."
      @party=[Pokemon.new(LEADS.fetch(starter),13),Pokemon.new(:NOIBAT,11),Pokemon.new(:PIKACHU,12)]
      @party.first.item=:SITRUSBERRY
      @opponent.party=@party
    end
    def move_id; :AERIALACE; end

    def start
      AlolaRoute03HauQA.need($game_temp.battle_rules.empty? && !$DEBUG &&
        !BattleCreationHelperMethods.skip_battle? && !BlueCampaign.active? && !BlueStory.story?,
        "skip, scaling or stale rules present")
      setBattleRule("single","canlose","cannotrun","noexp","nomoney","noanims","outcomevar",-1)
      decision=TrainerBattle.start_core(@opponent)
      AlolaRoute03HauQA.need(decision==1 && @ended==1 && @callback==1 &&
        @commands.between?(3,20) && @party.all?(&:fainted?),"all three native foes did not faint")
      [@starter,LEADS.fetch(@starter)].freeze
    ensure
      $game_temp.clear_battle_rules
    end

    def started(battle)
      mons=battle.pbParty(1).compact
      expected=[[LEADS.fetch(@starter),13,:SITRUSBERRY],[:NOIBAT,11,nil],[:PIKACHU,12,nil]]
      actual=mons.map { |m| [m.species,m.level,m.item&.id] }
      AlolaRoute03HauQA.need(@battle.nil? && battle.trainerBattle? && !battle.wildBattle? &&
         Array(battle.opponent)==[@opponent] && @opponent.trainer_type==TYPE &&
         mons==@party && actual==expected,"Hau roster or game trainer type differs #{actual.inspect}")
      @battle=battle
    end
  end

  module Witness
    def run
      AlolaRoute03HauQA.need(LEADS=={ROWLET: :POPPLIO,LITTEN: :ROWLET,POPPLIO: :LITTEN} &&
        GameData::TrainerType.exists?(TYPE),"Hau TrainerType or starter table missing")
      @hau_results={}
      @hau_denied=Hash.new(0)
      @hau_after_meadow=false
      super
      AlolaRoute03HauQA.need(position==FORK && @hau_results=={"Dulse"=>[:ROWLET,:POPPLIO],
        "Soliera"=>[:LITTEN,:ROWLET]} && @hau_denied=={early:1,forged:2,repeat:2},
        "Route 3 return, native Hau roster or refusal witness differs")
      File.binwrite("Data/blue-alola-route03-hau-pass.txt",
        [ENV.fetch("BLUE_ALOLA_ROUTE03_NONCE"),MARK,*@hau_results.values.flatten,
         @hau_results.length,@hau_denied.fetch(:early),@hau_denied.fetch(:forged),
         @hau_denied.fetch(:repeat),*position,0].join(","))
    end

    def action(from,to,*args)
      if from==AT && to==MEADOW
        with_hau { |actor| hau_press(actor,"Dulse",nil,:early) }
      end
      super
      return unless from==MEADOW && to==AT
      AlolaRoute03HauQA.need(position==AT && @meadow_results.keys==%w[Dulse Soliera] &&
        !@hau_after_meadow,"did not return to Hau after the Meadow reunion")
      @hau_after_meadow=true
      with_hau do |actor|
        @meadow_results.each do |name,result|
          hau_press(actor,name,result.dup.freeze,:forged)
          hau_press(actor,name,result,:won)
          hau_press(actor,name,result,:repeat)
        end
      end
    end

    def route03_base_events; @native_joined_verdant ? [] : [902]; end

    def with_hau
      owner=$game_map
      AlolaRoute03HauQA.need(position==AT && still? && owner.events.keys==route03_base_events,
        "wrong stage for Route 3 actor at #{position.inspect}; events=#{owner.events.keys.inspect}")
      event=RPG::Event.new(34,1)
      event.id=ID
      event.name="Hau"
      page=event.pages.fetch(0)
      page.graphic.character_name="NPC_USUM_Hau"
      page.trigger=0
      page.through=false
      page.list=[RPG::EventCommand.new(355,0,["AlolaRoute03HauQA.heard"]),
                 RPG::EventCommand.new(0,0,[])]
      live=Game_Event.new(6012,event,owner)
      owner.events[ID]=live
      yield live
    ensure
      if live
        AlolaRoute03HauQA.need(owner.events[ID].equal?(live),"Hau actor replaced")
        owner.events.delete(ID)
      end
    end

    def hau_press(actor,name,proof,expected)
      AlolaRoute03HauQA.need(still? && position==AT && @hau_attempt.nil? &&
        !$game_player.passable?(AT[1],AT[2],4),"encounter collision or state differs")
      before=recon_progress
      @hau_attempt=[name,proof]
      @hau_reply=nil
      $game_player.turn_left
      AlolaRoute03HauQA.watch(self,actor) do
        AlolaRoute03HauQA.need($game_player.check_event_trigger_there([0]) && actor.starting,
          "engine did not start Hau from the physical approach")
        if expected==:won
          settle_hau_battle
        else
          settle(AT)
        end
      end
      AlolaRoute03HauQA.need(@hau_reply==expected && recon_progress==before &&
        !$game_temp.player_transferring,"unexpected result for #{name}/#{expected}")
    ensure
      @hau_attempt=nil
    end

    def settle_hau_battle
      # Scene_Map.update enters the real battle loop synchronously. The
      # ordinary 12s walking/transfer observer is not a battle timeout.
      deadline=System.uptime+75
      stable=0
      loop do
        Graphics.update
        Input.update
        @scene.update
        stable=(position==AT && still?) ? stable+1 : 0
        return if stable>=3
        AlolaRoute03HauQA.need(System.uptime<deadline,
          "battle Action did not settle at #{position.inspect}; interpreter=#{pbMapInterpreter.running?}")
      end
    end

    def hau_heard
      AlolaRoute03HauQA.need(@hau_attempt && @hau_reply.nil?,"duplicate contact")
      name,proof=@hau_attempt
      owned=@meadow_results[name]
      @hau_reply=if !@hau_after_meadow
                   :early
                 elsif !owned || !owned.equal?(proof) || !proof.owner.equal?(@recon_owner)
                   :forged
                 elsif @hau_results.key?(name)
                   :repeat
                 else
                   @hau_results[name]=route03_hau_duel(PICKS.fetch(name),PICKS.keys.index(name))
                   :won
                 end
      @hau_denied[@hau_reply]+=1 unless @hau_reply==:won
    end

    def trace_hau(line)
      File.open("Data/blue-alola-route03-hau.trace","ab") { |file| file.puts(line) }
    end

    def route03_hau_duel(starter,variant)
      old_mode=$PokemonGlobal.blue_story_mode
      prior=$player.party.dup
      $PokemonGlobal.blue_story_mode=:battle
      ally=Pokemon.new(starter,70)
      ally.moves=[Pokemon::Move.new(:AERIALACE)]
      $player.party.replace([ally])
      EventHandlers.add(:on_end_battle,CALLBACK,
        proc { |decision,lose| AlolaReconBattleQA.duel&.callback(decision,lose) })
      trace_hau("native begin #{starter}")
      result=AlolaReconBattleQA.run_observed(Duel.new(starter,variant))
      trace_hau("native end #{result.inspect}")
      result
    rescue StandardError => e
      trace_hau(e.full_message)
      raise
    ensure
      EventHandlers.remove(:on_end_battle,CALLBACK)
      $player.party.replace(prior) if prior
      $PokemonGlobal.blue_story_mode=old_mode
    end
  end
end
AlolaRoute03MeadowNative::Witness.prepend(AlolaRoute03HauQA::Witness)
