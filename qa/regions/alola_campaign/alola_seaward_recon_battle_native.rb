# Gameplay QA only: no story flag, prize, published trainer or persistent state.
module AlolaReconBattleQA
  MARK="ALOLA_AL01BD_NATIVE_RECON_FURFROU_RETRY_OK"
  CALLBACK_KEY=:blue_alola_recon_duel_qa
  ROSTER={"Dulse"=>0,"Soliera"=>1}.freeze
  MOVE_FIELDS={
    GROWL: ["LowerTargetAttack1",2,0,0,:AllNearFoes,0].freeze,
    SANDATTACK: ["LowerTargetAccuracy1",2,0,0,:NearOther,0].freeze,
    BABYDOLLEYES: ["LowerTargetAttack1",2,0,1,:NearOther,0].freeze,
    HEADBUTT: ["FlinchTarget",0,70,0,:NearOther,30].freeze
  }.freeze
  MOVES=MOVE_FIELDS.keys.freeze

  def self.need(ok,why)
    AlolaReconContactQA.need(ok,"duel: #{why}")
  end

  def self.duel; @duel; end

  class Duel
    def initialize(name,goal)
      @name,@goal=name,goal
      @commands=0
      @opponent=NPCTrainer.new(@name,:GENTLEMAN,0)
      @opponent.lose_text="Fim do teste."
      @furfrou=Pokemon.new(:FURFROU,13)
      @furfrou.gender=ROSTER.fetch(name)
      @furfrou.ability=:FURCOAT
      @furfrou.moves=MOVES.map { |id| Pokemon::Move.new(id) }
      @opponent.party=[@furfrou]
    end
    def move_id; @goal==1 ? :AURASPHERE : :SPLASH; end

    def start
      AlolaReconBattleQA.need($game_temp.battle_rules.empty? && !$DEBUG &&
        !BattleCreationHelperMethods.skip_battle? && !BlueCampaign.active? && !BlueStory.story?,
        "skip, scaler or stale rule active")
      setBattleRule("single","canlose","cannotrun","noexp","nomoney","noanims","outcomevar",-1)
      result=TrainerBattle.start_core(@opponent)
      AlolaReconBattleQA.need(result==@goal && @ended==result && @callback==result &&
        @commands.between?(1,28) && @furfrou.fainted? == (result==1),
        "unexpected result #{result.inspect}/#{@ended.inspect}/#{@callback.inspect}, turns #{@commands}")
      result
    ensure
      $game_temp.clear_battle_rules
    end

    def started(battle)
      mon=battle.pbParty(1).compact
      AlolaReconBattleQA.need(@battle.nil? && battle.trainerBattle? && !battle.wildBattle? &&
        Array(battle.opponent)==[@opponent] && @opponent.trainer_type==:GENTLEMAN &&
        @opponent.name==@name && mon==[@furfrou] &&
        [@furfrou.species,@furfrou.level,@furfrou.gender,@furfrou.ability&.id,@furfrou.moves.map(&:id)] ==
          [:FURFROU,13,ROSTER.fetch(@name),:FURCOAT,MOVES],"wrong native opponent or roster")
      @battle=battle
    end

    def command(battle)
      AlolaReconBattleQA.need(battle.equal?(@battle) && @commands<28,"foreign battle or no finish")
      @commands+=1
    end

    def ended(battle,decision)
      AlolaReconBattleQA.need(battle.equal?(@battle) && @ended.nil? && decision==battle.decision,
        "unowned or repeated graphical finish")
      @ended=decision
    end

    def callback(decision,can_lose)
      AlolaReconBattleQA.need(can_lose.equal?(true) && @callback.nil? && @ended==decision,
        "unowned or repeated native result")
      @callback=decision
    end
  end

  module Scene
    def pbStartBattle(battle)
      super
      AlolaReconBattleQA.duel.started(battle)
    end
    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end
    def pbFightMenu(index,*)
      duel=AlolaReconBattleQA.duel
      slot=@battle.battlers[index].moves.index { |move| move && move.id==duel.move_id }
      AlolaReconBattleQA.need(!slot.nil? && (yield slot),"native player move not available")
      duel.command(@battle)
    end
    def pbEndBattle(result)
      AlolaReconBattleQA.duel.ended(@battle,result)
      super
    end
  end

  module Selector
    def create_battle_scene
      scene=super
      AlolaReconBattleQA.duel ? scene.extend(Scene) : scene
    end
  end

  def self.run(name,goal)
    need(@duel.nil? && ROSTER.key?(name) && [1,2].include?(goal),"foreign duel")
    run_observed(Duel.new(name,goal))
  end

  def self.run_observed(duel)
    need(@duel.nil? && duel.is_a?(Duel),"foreign observed battle")
    @duel=duel
    begin
      @duel.start
    ensure
      @duel=nil
    end
  end

  module Witness
    def recon_press(event)
      return super unless event.id==990
      super
      super
      super
    end

    def recon_heard(id,name)
      return super if id!=990
      results=@recon_outcomes.fetch(name) { @recon_outcomes[name]=[] }
      if results.length==2
        AlolaReconBattleQA.need(results==[2,1],"rematch blocked before win")
        @recon_refused+=1
        return
      end
      super if results.empty?  # Keep the original four-contact witness exact.
      goal=results.empty? ? 2 : 1
      ally=Pokemon.new(goal==2 ? :ROWLET : :SWAMPERT,goal==2 ? 1 : 70)
      ally.moves=[Pokemon::Move.new(goal==2 ? :SPLASH : :AURASPHERE)]
      $player.party.replace([ally])
      before=position
      result=AlolaReconBattleQA.run(name,goal)
      AlolaReconBattleQA.need(position==before && !$game_temp.player_transferring &&
        !ally.fainted? && $player.party==[ally] && @recon_progress==recon_progress,
        "duel changed progress, roster or map")
      results << result
    end

    def recon_progress
      [Marshal.dump($bag),$player.money,$player.badges.dup,
       Marshal.dump($game_switches),Marshal.dump($game_self_switches),
       Marshal.dump($PokemonGlobal.blue_story_wins)]
    end

    def recon_contact_roundtrip
      prior_party=$player.party.dup
      old_mode=$PokemonGlobal.blue_story_mode
      $PokemonGlobal.blue_story_mode=:battle
      AlolaReconBattleQA.need(defined?(DexNavMapData) && respond_to?(:safeAccessDexNav,true),
        "missing verified DexNav baseline")
      dex=safeAccessDexNav
      AlolaReconBattleQA.need(dex.is_a?(DexNavMapData) && !dex.is_active?,
        "DexNav baseline differs")
      MOVE_FIELDS.each do |id,expected|
        move=GameData::Move.get(id)
        seen=[move.function_code,move.category,move.power,move.priority,move.target,move.effect_chance]
        AlolaReconBattleQA.need(seen==expected,"compiled #{id} fields differ: #{seen.inspect}")
      end
      @recon_outcomes={}
      @recon_refused=0
      @recon_progress=recon_progress
      BattleCreationHelperMethods.singleton_class.prepend(Selector)
      EventHandlers.add(:on_end_battle,CALLBACK_KEY,
        proc { |d,lose| AlolaReconBattleQA.duel&.callback(d,lose) })
      super
      AlolaReconBattleQA.need(@recon_outcomes=={"Dulse"=>[2,1],"Soliera"=>[2,1]} &&
        @recon_refused==2 && @recon_progress==recon_progress,"recon result or progression leakage")
      File.binwrite("Data/blue-alola-recon-battle-pass.txt",
        [ENV.fetch("BLUE_ALOLA_ROUTE03_NONCE"),MARK,
         *@recon_outcomes.flat_map { |name,decisions| [name,*decisions] },@recon_refused,0].join(","))
    ensure
      EventHandlers.remove(:on_end_battle,CALLBACK_KEY)
      $player.party.replace(prior_party) if prior_party
      $PokemonGlobal.blue_story_mode=old_mode
    end
  end
end
AlolaRoute03MeadowNative::Witness.prepend(AlolaReconBattleQA::Witness)
