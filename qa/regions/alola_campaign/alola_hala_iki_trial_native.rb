# Hala QA only. Two receipts come from native events; Verdant is a test
# witness until its earlier real trial is connected in the same process.
module AlolaHalaIkiTrialQA
  MARK="ALOLA_AL01BL_NATIVE_HALA_RETRY_FIGHTINIUM_OK"
  AT=[6000,14,9].freeze
  ID=998
  ITEM=:FIGHTINIUMZ
  CALLBACK=:blue_alola_hala_trial_qa
  TRIO=[
    [:MACHOP,15,:GUTS,nil,[:KARATECHOP,:REVENGE,:FOCUSENERGY]].freeze,
    [:MAKUHITA,15,:THICKFAT,nil,[:ARMTHRUST,:SANDATTACK,:FAKEOUT]].freeze,
    [:CRABRAWLER,16,:IRONFIST,ITEM,[:PURSUIT,:POWERUPPUNCH,:LEER]].freeze,
  ].freeze
  Proof=Struct.new(:owner,:kind)

  def self.need(ok,text)
    AlolaReconContactQA.need(ok,"Hala QA: #{text}")
  end

  def self.watch(w,actor)
    need(@w.nil? && @actor.nil?,"nested Hala Action")
    @w,@actor=w,actor
    begin
      yield
    ensure
      @w=@actor=nil
    end
  end

  def self.heard
    need(@w && @actor && @w.position==AT && $game_player.direction==8 &&
      pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(@actor) &&
      $game_map.events[ID].equal?(@actor),"foreign or off-tile contact")
    @w.hala_heard
  end

  class Trial < AlolaReconBattleQA::Duel
    def initialize(goal)
      @goal=goal
      @commands=0
      @opponent=NPCTrainer.new("Hala",:GENTLEMAN,0)
      @opponent.lose_text="Fim do teste."
      @opponent.items=[:ZRING]
      @roster=TRIO.map do |species,level,ability,item,moves|
        p=Pokemon.new(species,level)
        p.gender=0
        p.ability=ability
        p.item=item if item
        p.moves=moves.map { |move| Pokemon::Move.new(move) }
        p
      end
      @opponent.party=@roster
    end

    def move_id; @goal==2 ? :SPLASH : :AERIALACE; end

    def started(battle)
      mons=battle.pbParty(1).compact
      shape=mons.map { |p| [p.species,p.level,p.ability&.id,p.item&.id,p.moves.map(&:id)] }
      AlolaHalaIkiTrialQA.need(@battle.nil? && battle.trainerBattle? && !battle.wildBattle? &&
        Array(battle.opponent)==[@opponent] && mons==@roster && shape==TRIO &&
        @opponent.trainer_type==:GENTLEMAN && @opponent.name=="Hala","battle missed the exact Hala roster")
      @battle=battle
    end

    def start
      AlolaHalaIkiTrialQA.need($game_temp.battle_rules.empty? && !$DEBUG &&
        !BattleCreationHelperMethods.skip_battle? && !BlueCampaign.active? && !BlueStory.story?,
        "unexpected battle mode, skip or rules")
      setBattleRule("single","canlose","cannotrun","noexp","nomoney","noanims","outcomevar",-1)
      result=TrainerBattle.start_core(@opponent)
      AlolaHalaIkiTrialQA.need(result==@goal && result==@ended && result==@callback &&
        @commands.between?(1,28) && @roster.all?(&:fainted?)==(result==1),"wrong native Hala result")
      result
    ensure
      $game_temp.clear_battle_rules
    end
  end

  module Witness
    def after_iki_platform
      super
      challenger=@hala_challenger || "Dulse"
      AlolaHalaIkiTrialQA.need(position==AT && still? && @meadow_results.key?(challenger) &&
        @bridge_ticket_used && @kukui_invites.fetch(challenger).owner.equal?(@recon_owner) &&
        $game_map.events.empty? && !@hala_ready,"Hala location was not reached from the owned chain")
      crystal=GameData::Item.try_get(ITEM)
      AlolaHalaIkiTrialQA.need(crystal && crystal.is_key_item? && crystal.has_flag?("ZCrystal") &&
        $bag.quantity(ITEM)==0,"expected native Fightinium Z key crystal")
      @hala_ready=Proof.new(@recon_owner,:iki_return).freeze
      @verdant_qa=nil
      @hala_results=[]
      @hala_awards=0
      @hala_denied=0
      with_hala do |actor|
        hala_press(actor,nil,:missing)
        # This is explicitly a fixture, not a replay of Verdant in the route.
        @verdant_qa=@hala_real_verdant || Proof.new(@recon_owner,:verdant_qa_fixture).freeze
        hala_press(actor,Object.new.freeze,:forged)
        hala_press(actor,@verdant_qa,:lost)
        hala_press(actor,@verdant_qa,:won)
        hala_press(actor,@verdant_qa,:repeat)
      end
      AlolaHalaIkiTrialQA.need(@hala_results==[2,1] && @hala_awards==1 && @hala_denied==3 &&
        $bag.quantity(ITEM)==1 && position==AT && $game_map.events.empty?,"Hala result or cleanup differs")
      File.binwrite("Data/blue-alola-hala-trial-pass.txt",
        [ENV.fetch("BLUE_ALOLA_ROUTE03_NONCE"),MARK,*@hala_results,@hala_awards,
         @hala_denied,1,*position,0].join(","))
    end

    def with_hala
      owner=$game_map
      need=AlolaHalaIkiTrialQA
      need.need(owner.events.empty? && position==AT,"Hala found a foreign event")
      event=RPG::Event.new(14,8)
      event.id=ID
      event.name="Hala"
      page=event.pages.fetch(0)
      page.graphic.character_name="NPC_FRLG_Gentleman"
      page.trigger=0
      page.through=false
      page.list=[RPG::EventCommand.new(355,0,["AlolaHalaIkiTrialQA.heard"]),
                 RPG::EventCommand.new(0,0,[])]
      actor=Game_Event.new(6000,event,owner)
      owner.events[ID]=actor
      yield actor
    ensure
      if actor
        AlolaHalaIkiTrialQA.need(owner.events.delete(ID).equal?(actor),"Hala actor was replaced")
      end
    end

    def hala_press(actor,proof,expected)
      before=recon_progress
      AlolaHalaIkiTrialQA.need(position==AT && still? && @hala_attempt.nil? &&
        !@hala_action && !$game_player.passable?(AT[1],AT[2],8),"wrong Action approach")
      @hala_action=true
      @hala_attempt=proof
      @hala_reply=nil
      $game_player.turn_up
      AlolaHalaIkiTrialQA.watch(self,actor) do
        AlolaHalaIkiTrialQA.need($game_player.check_event_trigger_there([0]) &&
          actor.starting,"native Hala Action did not start")
        deadline=System.uptime+90
        ticks=0
        while ticks<3
          Graphics.update
          Input.update
          @scene.update
          ticks=(position==AT && still?) ? ticks+1 : 0
          AlolaHalaIkiTrialQA.need(System.uptime<deadline || ticks==3,"native Action timeout")
        end
      end
      unchanged=expected==:won ? iki_chain_progress_preserved?(before) : recon_progress==before
      AlolaHalaIkiTrialQA.need(@hala_reply==expected && unchanged,"wrong state or result for #{expected}")
    ensure
      @hala_attempt=nil
      @hala_action=false
    end

    def hala_heard
      AlolaHalaIkiTrialQA.need(@hala_action && @hala_reply.nil? && @hala_ready.owner.equal?(@recon_owner),
        "unexpected Hala interpreter state")
      @hala_reply=if !@verdant_qa
                    :missing
                  elsif !@verdant_qa.equal?(@hala_attempt)
                    :forged
                  elsif @hala_results==[2,1]
                    :repeat
                  else
                    goal=@hala_results.empty? ? 2 : 1
                    value=hala_duel(goal)
                    @hala_results << value
                    if value==1
                      AlolaHalaIkiTrialQA.need($bag.quantity(ITEM)==0 && $bag.add(ITEM,1) &&
                        $bag.quantity(ITEM)==1,"native bag failed to deliver exactly one crystal")
                      @hala_awards+=1
                      after_hala_crystal
                      :won
                    else
                      :lost
                    end
                  end
      @hala_denied+=1 if [:missing,:forged,:repeat].include?(@hala_reply)
    end

    def after_hala_crystal; end

    def trace_hala(line)
      File.open("Data/blue-alola-hala-trial.trace","ab") { |f| f.puts(line) }
    end

    def hala_duel(goal)
      previous=$player.party.dup
      old_mode=$PokemonGlobal.blue_story_mode
      $PokemonGlobal.blue_story_mode=:battle
      actor=Pokemon.new(goal==2 ? :ROWLET : :SWAMPERT,goal==2 ? 1 : 70)
      actor.moves=[Pokemon::Move.new(goal==2 ? :SPLASH : :AERIALACE)]
      $player.party.replace([actor])
      EventHandlers.add(:on_end_battle,CALLBACK,
        proc { |d,lose| AlolaReconBattleQA.duel&.callback(d,lose) })
      trace_hala("begin #{goal}")
      result=AlolaReconBattleQA.run_observed(Trial.new(goal))
      trace_hala("end #{result}")
      result
    rescue StandardError => e
      trace_hala(e.full_message)
      raise
    ensure
      EventHandlers.remove(:on_end_battle,CALLBACK)
      $player.party.replace(previous) if previous
      $PokemonGlobal.blue_story_mode=old_mode
    end

    def iki_chain_progress_preserved?(baseline)
      return super unless @hala_awards==1
      # Account for the one expected bag addition and nothing else.
      copy=Marshal.load(baseline.first)
      AlolaHalaIkiTrialQA.need(copy.quantity(ITEM)==0 && copy.add(ITEM,1),"unexpected baseline crystal")
      recon_progress==[Marshal.dump(copy),*baseline.drop(1)]
    end
  end
end

AlolaRoute03MeadowNative::Witness.prepend(AlolaHalaIkiTrialQA::Witness)
