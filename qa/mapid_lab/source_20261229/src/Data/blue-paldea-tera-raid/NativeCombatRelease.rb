# Pilot adapter. Load AFTER all Essentials plugins, ONLY inside a disposable QA game.
# No UI / no save, capture, reward, progression, or production activation.
module BluePaldeaTeraRaid
  class NativeCombat
    INDICES = [0, 2, 4, 6, 1].freeze
    class Unsupported < StandardError; end
    # Strict, presentation-only sink. Missing engine callbacks fail loudly.
    class Presentation
      class SpriteState
        attr_accessor :vanishMode, :prepare_mosaic, :visible, :opacity
        def initialize
          @vanishMode = 0
          @visible = true
          @opacity = 255
        end
      end
      attr_reader :sprites, :events
      def initialize
        @events = []
        @sprites = {}
        INDICES.each do |i|
          @sprites["pokemon_#{i}"] = SpriteState.new
          @sprites["shadow_#{i}"] = SpriteState.new
        end
      end
      [:pbDisplay, :pbDisplayPaused, :pbDisplayBrief, :pbAnimation,
       :pbCommonAnimation, :pbHPChanged, :pbFaintBattler, :pbAnimateSubstitute,
       :pbChangePokemon, :pbRefresh, :pbRefreshOne, :pbRefreshEverything,
       :pbDamageAnimation, :pbHitAndHPLossAnimation, :pbAbilitySplash,
       :pbShowAbilitySplash, :pbHideAbilitySplash, :pbReplaceAbilitySplash,
       :pbRefreshBattle, :pbTrainerSendOut, :pbSendOutBattlers,
       :pbRecall, :pbUpdate, :pbFrameUpdate, :pbWait, :pbShowHelp,
       :pbHideHelp, :pbForceEndSpeech, :pbTeraBurst, :pbRevertBattlerStart, :pbRevertTera, :pbPlayBattlerCry].each do |name|
        define_method(name) { |*args| @events << [name, args.map { |v| v.is_a?(Battle::Battler) ? v.index : v.to_s }]; nil }
      end
    end

    # No call to pbStartBattle (ordinary turn orchestration). Actual battlers are
    # instantiated once in a single context and individually use native moves.
    class Context < Battle
      attr_accessor :raid_adapter
      def initialize(scene, party, boss, trainers, seed)
        # This Context uses fixed raid encounter parameters, not BlueStory
        # wild scaling/replacement. Current wrapped Battle constructor can
        # rewrite an ordinary wild party based on global player progression.
        # Keep the original isolated actor objects, and restore any level
        # adjustment BEFORE native battlers are created. No global flag/patch.
        @raid_input_party = party.dup
        @raid_input_levels = party.map(&:level)
        @raid_input_species = party.map(&:species)
        @raid_input_boss = boss
        @raid_input_boss_level = boss.level
        @raid_input_boss_species = boss.species
        @raid_initializing = true
        begin
          super(scene, party.dup, [boss], trainers, nil)
        ensure
          @raid_initializing = false
        end
        @party1 = @raid_input_party
        @party2 = [@raid_input_boss]
        @party1.each_with_index do |pkmn,i|
          raise NativeCombat::Unsupported,"raid actor species changed in constructor" unless pkmn.species == @raid_input_species[i]
          pkmn.level = @raid_input_levels[i] if pkmn.level != @raid_input_levels[i]
        end
        raise NativeCombat::Unsupported,"raid boss species changed in constructor" unless boss.species == @raid_input_boss_species
        boss.level = @raid_input_boss_level if boss.level != @raid_input_boss_level
        boss.calc_stats
        boss.hp = boss.totalhp
        @sideSizes = [4, 1]
        @party1starts = [0,1,2,3]
        @party2starts = [0]
        @internalBattle = false
        @canRun = @canSwitch = @expGain = @moneyGain = false
        @showAnims = false
        @disablePokeBalls = true
        @raid_rng = Random.new(seed)
      end
      def pbGetOwnerIndexFromBattlerIndex(i); i.even? ? i / 2 : 0; end
      def nearBattlers?(a,b); a != b; end
      def pbRandom(num); @raid_rng.rand(num); end
      def wildBattle?; !@raid_initializing; end
      # Disable non-raid special actions and legacy raid hooks.
      def pbCanMegaEvolve?(*); false; end
      def pbCanDynamax?(*); false; end
      def pbCanZMove?(*); false; end
      def pbCanTerastallize?(*); false; end
      # Raid scheduler owns terminal state. Native EXP/Pokedex are not written.
      def pbJudge; @decision = 0; end
      def pbSetSeen(*); end
      def pbSetDefeated(*); end
      def pbGainExp(*); end
      def pbDisplay(msg); @scene.pbDisplay(msg); end
      def pbDisplayPaused(msg); @scene.pbDisplayPaused(msg); end
      def pbDisplayBrief(msg); @scene.pbDisplayBrief(msg); end
      def pbDisplayConfirm(*); false; end
      def pbAnimation(*args); @scene.pbAnimation(*args); end
      def pbCommonAnimation(*args); @scene.pbCommonAnimation(*args); end
      def prepare!
        @party1.each_with_index do |pkmn, i|
          pbCreateBattler(2*i, pkmn, i)
          @battlers[2*i].extend(NativeCombat::RaidBattlerMoveScope)
          @usedInBattle[0][i] = true
        end
        pbCreateBattler(1, @party2[0], 0)
        @battlers[1].extend(NativeCombat::OrdinaryBossLaneTargets)
        @battlers[1].extend(NativeCombat::RaidBattlerMoveScope)
        @battlers[1].extend(NativeCombat::RaidBossStatusImmunities)
        @battlers[1].extend(NativeCombat::RaidBossFormulaHP)
        # Raid bosses have unlimited PP; native pbReducePP leaves negative PP unchanged.
        @battlers[1].moves.each { |move| move.pp=-1 }
        @usedInBattle[1][0] = true
        @battleAI.create_ai_objects
        pbOnAllBattlersEnteringBattle
        @raid_input_levels.each_with_index do |level,i|
          raise NativeCombat::Unsupported,"raid actor level changed after setup" unless @battlers[2*i].level == level && @battlers[2*i].pokemon.level == level
        end
        raise NativeCombat::Unsupported,"raid boss level changed after setup" unless @battlers[1].level == @raid_input_boss_level && @battlers[1].pokemon.level == @raid_input_boss_level
      end
      # Native AI scoring limited to the lane for ordinary reply only.
      def allOtherSideBattlers(*args)
        ret=super
        return ret unless @raid_ai_lane && args[0] == 1
        ret.select { |b| b.index==@raid_ai_lane }
      end
      def with_raid_ai_lane(lane)
        previous=@raid_ai_lane
        begin
          @raid_ai_lane=lane
          yield
        ensure
          @raid_ai_lane=previous
        end
      end
      def register_raid_choice!(index,move_index,target_index)
        pbClearChoice(index)
        if move_index == -1
          pbAutoChooseMove(index,false)
        else
          raise NativeCombat::Unsupported,"planned native move unavailable #{index}/#{move_index}" unless pbRegisterMove(index,move_index,false)
        end
        pbRegisterTarget(index,target_index)
      end
      def plan_raid_priority!(actor, actor_move, boss_move, boss_reply)
        clear_raid_plan!
        register_raid_choice!(actor,actor_move,1)
        register_raid_choice!(1,boss_move,actor) if boss_reply
        @raid_planned_indices=boss_reply ? [actor,1] : [actor]
        # Calculate once; this is actual native speed, priority, subpriority,
        # item/ability hooks, Trick Room and randomized native tie resolution.
        pbCalculatePriority(true)
        order=pbPriority.select { |b| @raid_planned_indices.include?(b.index) }.map(&:index)
        unless order.sort == @raid_planned_indices.sort
          raise NativeCombat::Unsupported,"native action priority omitted a planned battler"
        end
        @raid_plan_entries=@priority.select { |e| @raid_planned_indices.include?(e[0].index) }.map do |e|
          {native_index:e[0].index,speed:e[1],ability_bracket:e[2],item_bracket:e[3],subpriority:e[4],priority:e[5],tie:e[6]}
        end
        {order:order, entries:@raid_plan_entries, boss_move_id: boss_reply ? @choices[1][2].id : nil}
      end
      def raid_planned_choice?(i,idx,t)
        @raid_planned_indices && @raid_planned_indices.include?(i) &&
          @choices[i][0]==:UseMove && @choices[i][1]==idx && @choices[i][3]==t
      end
      def raid_consume_choice!(i)
        return unless @raid_planned_indices
        @raid_planned_indices.delete(i)
        @raid_planned_indices=nil if @raid_planned_indices.empty?
      end
      def clear_raid_plan!
        (@raid_planned_indices || []).each { |i| pbClearChoice(i) }
        @raid_planned_indices=nil
        @raid_plan_entries=nil
      end
      def with_ordinary_boss_target(target)
        previous=@raid_ordinary_boss_target
        begin
          @raid_ordinary_boss_target=target
          yield
        ensure
          @raid_ordinary_boss_target=previous
        end
      end
      attr_reader :raid_ordinary_boss_target, :raid_scripted_single_target, :raid_scripted_spread_count
      def with_scripted_targets(single:nil,spread_count:nil)
        old_single=@raid_scripted_single_target
        old_spread=@raid_scripted_spread_count
        begin
          @raid_scripted_single_target=single
          @raid_scripted_spread_count=spread_count
          yield
        ensure
          @raid_scripted_single_target=old_single
          @raid_scripted_spread_count=old_spread
        end
      end
      # Source-backed Tera Raid collective EOR subset. Never invokes ordinary
      # pbEndOfRoundPhase/pbEORSwitch/party EXP/judgement/position shifting.
      def raid_speed_order
        pbCalculatePriority(true)
        pbPriority(true).reject(&:fainted?)
      end
      def raid_record_hp(battler)
        battler.index==1 ? battler.pokemon.raid_record_hp : battler.totalhp
      end
      def raid_status_kind!(b,kind)
        return if b.fainted? || b.status!=kind
        return pbEORStatusProblemDamage([b]) unless b.index==1
        # Native QA02 Battle_EndOfRoundPhase status routines, substituting only
        # unmultiplied record HP in damage/heal formula for the raid boss.
        if kind==:POISON
          if b.statusCount>0
            b.effects[PBEffects::Toxic]=[b.effects[PBEffects::Toxic]+1,16].min
          end
          if b.hasActiveAbility?(:POISONHEAL)
            if b.canHeal?
              anim=GameData::Status.get(:POISON).animation
              pbCommonAnimation(anim,b) if anim
              pbShowAbilitySplash(b)
              b.pbRecoverHP(raid_record_hp(b)/8)
              pbDisplay(_INTL("{1}'s HP was restored.",b.pbThis))
              pbHideAbilitySplash(b)
            end
            return
          end
          return unless b.takesIndirectDamage?
          damage=raid_record_hp(b)/8
          damage=raid_record_hp(b)*b.effects[PBEffects::Toxic]/16 if b.statusCount>0
        else
          return unless b.takesIndirectDamage?
          damage=raid_record_hp(b)/16
          damage=(damage/2.0).round if b.hasActiveAbility?(:HEATPROOF)
        end
        b.droppedBelowHalfHP=false
        b.pbContinueStatus { b.pbReduceHP(damage,false) }
        b.pbItemHPHealCheck
        b.pbAbilitiesOnDamageTaken
        b.pbFaint if b.fainted?
        b.droppedBelowHalfHP=false
      end
      def raid_weather_phase!(order,pending)
        # Standard native weather duration and ability/damage callbacks.
        # Original boss Sandstorm-base-vs-pool is not independently established.
        # Don't silently inflict multiplied HP damage in this exceptional case.
        list=order
        b=@battlers[1]
        if b && !b.fainted? && @field.weatherDuration!=1
          hazard=(@field.weather==:Sandstorm && b.takesSandstormDamage?)
          hazard ||= ([:Sun,:HarshSun,:Rain,:HeavyRain,:Hail].include?(@field.weather) &&
                      b.hasActiveAbility?([:DRYSKIN,:SOLARPOWER,:RAINDISH,:ICEBODY]))
          if hazard
            list=order.reject { |x| x.index==1 }
            pending << :boss_weather_hp_formula_unverified
          end
        end
        pbEOREndWeather(list)
      end
      def raid_terrain_healing!(b)
        return if b.fainted?
        return pbEORTerrainHealing(b) unless b.index==1
        return unless @field.terrain==:Grassy && b.affectedByTerrain? && b.canHeal?
        b.pbRecoverHP(raid_record_hp(b)/16)
        pbDisplay(_INTL("{1}'s HP was restored.",b.pbThis))
      end
      def raid_healing_item!(b,pending)
        return if b.fainted? || !b.itemActive?
        return Battle::ItemEffects.triggerEndOfRoundHealing(b.item,b,self) unless b.index==1
        if b.hasActiveItem?(:LEFTOVERS)
          if b.canHeal?
            pbCommonAnimation("UseItem",b)
            b.pbRecoverHP(raid_record_hp(b)/16)
            pbDisplay(_INTL("{1} restored a little HP using its {2}!",b.pbThis,b.itemName))
          end
        elsif b.hasActiveItem?(:BLACKSLUDGE)
          pending << :boss_black_sludge_record_hp_inference
          if b.pbHasType?(:POISON) && b.canHeal?
            pbCommonAnimation("UseItem",b)
            b.pbRecoverHP(raid_record_hp(b)/16)
            pbDisplay(_INTL("{1} restored a little HP using its {2}!",b.pbThis,b.itemName))
          elsif !b.pbHasType?(:POISON) && b.takesIndirectDamage?
            pbCommonAnimation("UseItem",b)
            b.pbTakeEffectDamage(raid_record_hp(b)/8) { pbDisplay(_INTL("{1} is hurt by its {2}!",b.pbThis,b.itemName)) }
          end
        else
          Battle::ItemEffects.triggerEndOfRoundHealing(b.item,b,self)
        end
      end
      def raid_healing_residual!(order,pending)
        # Source residual IDs 36 Aqua Ring, 21 Ingrain, 18 Leech Seed.
        [[:AquaRing,"Aqua Ring restored {1}'s HP!"],[:Ingrain,"{1} absorbed nutrients with its roots!"]].each do |key,msg|
          effect=PBEffects.const_get(key)
          order.each do |b|
            next if b.fainted? || !b.effects[effect] || !b.canHeal?
            pending << :boss_aqua_ingrain_record_hp_inference if b.index==1
            amount=raid_record_hp(b)/16
            amount=(amount*1.3).floor if b.hasActiveItem?(:BIGROOT)
            b.pbRecoverHP(amount)
            pbDisplay(_INTL(msg,b.pbThis(true)))
          end
        end
        order.each do |b|
          next if b.fainted? || b.effects[PBEffects::LeechSeed]<0 || !b.takesIndirectDamage?
          recipient=@battlers[b.effects[PBEffects::LeechSeed]]
          next if !recipient || recipient.fainted?
          pbCommonAnimation("LeechSeed",recipient,b)
          b.pbTakeEffectDamage(raid_record_hp(b)/8) do |lost|
            recipient.pbRecoverHPFromDrain(lost,b,_INTL("{1}'s health is sapped by Leech Seed!",b.pbThis))
            recipient.pbAbilitiesOnDamageTaken
          end
          recipient.pbFaint if recipient.fainted?
        end
      end
      def raid_curse_trap_salt!(order,pending)
        # Source curse 10, trap 8, Salt Cure 46. Native Gen9 Salt Cure uses
        # Water/Steel fraction 4, normal fraction 8.
        order.each do |b|
          next if b.fainted? || !b.effects[PBEffects::Curse] || !b.takesIndirectDamage?
          pending << :boss_curse_record_hp_inference if b.index==1
          b.pbTakeEffectDamage(raid_record_hp(b)/4) { pbDisplay(_INTL("{1} is afflicted by the curse!",b.pbThis)) }
        end
        order.each do |b|
          next if b.fainted?
          if b.index==1 && b.effects[PBEffects::Trapping]>0
            # Native trap calculation mirrored with original record HP;
            # boss-specific formula not separately observed.
            pending << :boss_trap_record_hp_inference
            b.effects[PBEffects::Trapping]-=1
            move_name=GameData::Move.get(b.effects[PBEffects::TrappingMove]).name
            if b.effects[PBEffects::Trapping]==0
              pbDisplay(_INTL("{1} was freed from {2}!",b.pbThis,move_name))
              next
            end
            anim=TRAPPING_MOVE_COMMON_ANIMATIONS[b.effects[PBEffects::TrappingMove]] || "Wrap"
            pbCommonAnimation(anim,b)
            next unless b.takesIndirectDamage?
            frac=@battlers[b.effects[PBEffects::TrappingUser]]&.hasActiveItem?(:BINDINGBAND) ? 6 : 8
            @scene.pbDamageAnimation(b)
            b.pbTakeEffectDamage(raid_record_hp(b)/frac,false) { pbDisplay(_INTL("{1} is hurt by {2}!",b.pbThis,move_name)) }
          else
            pbEORTrappingDamage(b)
          end
        end
        order.each do |b|
          next if b.fainted? || !b.effects[PBEffects::SaltCure] || !b.takesIndirectDamage?
          pbCommonAnimation("SaltCure",b)
          fraction=(b.pbHasType?(:STEEL) || b.pbHasType?(:WATER)) ? 4 : 8
          b.pbTakeEffectDamage(raid_record_hp(b)/fraction) { pbDisplay(_INTL("{1} is hurt by Salt Cure!",b.pbThis)) }
        end
      end
      def raid_early_collective_eor!(pending)
        clear_raid_plan!
        @endOfRound=true
        # Actual source has independent Speed sorts after weather and future sight.
        raid_weather_phase!(raid_speed_order,pending)
        raid_speed_order
        @positions.each_with_index { |pos,index| pbEORUseFutureSight(pos,index) if pos }
        third=raid_speed_order
        third.each do |b|
          next if b.fainted?
          raid_terrain_healing!(b)
          Battle::AbilityEffects.triggerEndOfRoundHealing(b.ability,b,self) if b.abilityActive?
          raid_healing_item!(b,pending)
        end
        fourth=raid_speed_order
        raid_healing_residual!(fourth,pending)
        [:POISON,:BURN].each { |status| fourth.each { |b| raid_status_kind!(b,status) } }
        raid_curse_trap_salt!(fourth,pending)
        # Other numerical residual IDs have not all been decoded; no fabricated
        # native switch/expiry sequence. Caller records explicit pending status.
      ensure
        @endOfRound=false
      end
      def raid_late_collective_eor!(pending)
        @endOfRound=true
        # Grassy healing happened before terrain decrement, including expiry.
        pbEOREndTerrain
        fifth=raid_speed_order
        fifth.each do |b|
          next if b.fainted?
          Battle::AbilityEffects.triggerEndOfRoundEffect(b.ability,b,self) if b.abilityActive?
          Battle::AbilityEffects.triggerEndOfRoundGainItem(b.ability,b,self) if b.abilityActive?
        end
        pending << :late_field_effect_order_unverified
      ensure
        @endOfRound=false
      end
      def raid_late_orbs!
        @endOfRound=true
        raid_speed_order.each do |b|
          next if b.fainted? || !b.itemActive?
          # Exact source Flame/Toxic Orb at the end. Other item effects need
          # their specific original order, not arbitrary normal-battle order.
          Battle::ItemEffects.triggerEndOfRoundEffect(b.item,b,self) if b.hasActiveItem?([:FLAMEORB,:TOXICORB])
        end
      ensure
        @endOfRound=false
      end

      def next_action!(i)
        # Native turnCount is only the move bookkeeping serial in this context.
        # The external scheduler never derives elapsed time from this value.
        @turnCount += 1
        @battlers[i].turnCount += 1
        @usedInBattle[0][i / 2] = true if i.even?
        @battlers.compact.each { |b| b.damageState.reset }
        @successStates[i].clear
        pbCalculatePriority(true) unless @raid_planned_indices && @raid_planned_indices.include?(i)
      end
      def native_choice(i)
        @battleAI.pbDefaultChooseEnemyCommand(i) if @battleAI.respond_to?(:pbDefaultChooseEnemyCommand)
        @choices[i]
      end
    end

    # Extend only the single boss battler. Native target resolution still
    # decides valid targets, accuracy and effects; a normal reply cannot hit
    # other lanes even if the move ordinarily spreads. Scripted global moves
    # do not use this scope.
    module OrdinaryBossLaneTargets
      def pbFindTargets(choice,move,user)
        # For a scripted RandomNearFoe move the original raid draws once when
        # the action is queued. Preserve that actual selected standing target.
        selected=@battle.raid_scripted_single_target
        if selected && move.pbTarget(user).id==:RandomNearFoe
          targets=[]
          pbAddTarget(targets,user,@battle.battlers[selected],move)
        else
          targets=super
        end
        lane=@battle.raid_ordinary_boss_target
        return targets if lane.nil?
        targets.select { |b| b.index.odd? || b.index==lane }
      end
    end
    # Raid move restrictions are attached ONLY to isolated native battlers'
    # actual move objects (including nested pbUseMove calls). Native
    # pbMoveFailed? runs after PP reduction, before damage/self-KO;
    # pbFailsAgainstTarget? runs before per-hit accuracy RNG.
    module RaidBattlerMoveScope
      def pbUseMove(choice,*args)
        m=choice && choice[2]
        m.extend(NativeCombat::RaidMoveRestrictions) if m.is_a?(Battle::Move) &&
          !m.singleton_class.ancestors.include?(NativeCombat::RaidMoveRestrictions)
        super
      end
      def pbSuccessCheckAgainstTarget(move,user,target,targets)
        # Covers any forced move substitution before target validation.
        move.extend(NativeCombat::RaidMoveRestrictions) unless
          move.singleton_class.ancestors.include?(NativeCombat::RaidMoveRestrictions)
        super
      end
    end
    module RaidBossStatusImmunities
      def pbFlinch(*args); false; end
      def pbCanAttract?(user,showMessages=true)
        @battle.pbDisplay(_INTL("{1} is unaffected!",pbThis)) if showMessages
        false
      end
      def pbAttract(*args); false; end
    end
    module RaidMoveRestrictions
      REFUSED=[:DESTINYBOND,:PERISHSONG,:IMPRISON,:HEALINGWISH,:LUNARDANCE,
               :TELEPORT,:GUARDSPLIT,:POWERSPLIT,:ALLYSWITCH].freeze
      SELF_KO=[:EXPLOSION,:SELFDESTRUCT,:MISTYEXPLOSION,:FINALGAMBIT].freeze
      PLAYER_REFUSED=[:ENCORE,:MIMIC].freeze
      BOSS_TARGET_IMMUNE=[:ATTRACT,:TORMENT,:DISABLE,:ENCORE].freeze
      FRACTIONAL_PENDING=[:SUPERFANG,:RUINATION,:ENDEAVOR,:NATURESMADNESS,:PAINSPLIT].freeze
      DIRECT_FOE_TARGETS=[:NearFoe,:Foe,:NearOther,:Other,:RandomNearFoe,
                          :AllNearFoes,:AllFoes].freeze
      def pbMoveFailed?(user,targets)
        rejected=REFUSED.include?(id) || SELF_KO.include?(id) ||
                 (user.index.even? && PLAYER_REFUSED.include?(id)) ||
                 [:TRICK,:SWITCHEROO,:ROAR,:WHIRLWIND].include?(id)
        if rejected
          @battle.pbDisplay(_INTL("But it failed!"))
          return true
        end
        super
      end
      def pbFailsAgainstTarget?(user,target,show_message)
        if target.index==1 && user.index!=1
          ohko=(defined?(Battle::Move::OHKO) && is_a?(Battle::Move::OHKO)) ||
               [:FISSURE,:GUILLOTINE,:HORNDRILL,:SHEERCOLD].include?(id)
          pending=FRACTIONAL_PENDING.include?(id)
          blocked_status=@battle.raid_adapter.shield_active? && statusMove? &&
                         DIRECT_FOE_TARGETS.include?(pbTarget(user).id)
          if ohko || pending || BOSS_TARGET_IMMUNE.include?(id) || blocked_status
            # Native move failure; fractional record-HP conversion remains
            # explicitly unsupported, not a false full-pool implementation.
            @battle.raid_adapter.record_restriction_pending(id) if pending
            @battle.pbDisplay(_INTL("But it failed!")) if show_message
            return true
          end
        end
        super
      end
      def pbAdditionalEffectChance(user,target,effectChance=0)
        return 0 if target.index==1 &&
                    defined?(Battle::Move::FlinchTarget) && is_a?(Battle::Move::FlinchTarget)
        super
      end
      def pbFlinchChance(user,target)
        return 0 if target.index==1 # Native item/ability King's Rock, Stench: no RNG draw
        super
      end
      def pbAdditionalEffect(user,target)
        if target.index==1
          # Native combined elemental-fang functions have independent status
          # and flinch RNG. Keep status native; omit ONLY flinch draw/effect.
          if defined?(Battle::Move::ParalyzeFlinchTarget) && is_a?(Battle::Move::ParalyzeFlinchTarget)
            return if target.damageState.substitute
            chance=pbAdditionalEffectChance(user,target,10)
            target.pbParalyze(user) if chance>0 && target.pbCanParalyze?(user,false,self) && @battle.pbRandom(100)<chance
            return
          elsif defined?(Battle::Move::BurnFlinchTarget) && is_a?(Battle::Move::BurnFlinchTarget)
            return if target.damageState.substitute
            chance=pbAdditionalEffectChance(user,target,10)
            target.pbBurn(user) if chance>0 && target.pbCanBurn?(user,false,self) && @battle.pbRandom(100)<chance
            return
          elsif defined?(Battle::Move::FreezeFlinchTarget) && is_a?(Battle::Move::FreezeFlinchTarget)
            return if target.damageState.substitute
            chance=pbAdditionalEffectChance(user,target,10)
            target.pbFreeze if chance>0 && target.pbCanFreeze?(user,false,self) && @battle.pbRandom(100)<chance
            return
          end
        end
        super
      end
      def pbEffectAfterAllHits(user,target)
        # Verified native UserTakesTargetItem performs ONLY the transfer here;
        # suppress transfer while the native damaging hit remains intact.
        return if [:THIEF,:COVET].include?(id) ||
                  (defined?(Battle::Move::UserTakesTargetItem) && is_a?(Battle::Move::UserTakesTargetItem))
        super
      end
      def pbSwitchOutTargetEffect(user,targets,numHits,switchedBattlers)
        return if (defined?(Battle::Move::SwitchOutTargetDamagingMove) && is_a?(Battle::Move::SwitchOutTargetDamagingMove)) ||
                  (defined?(Battle::Move::SwitchOutTargetStatusMove) && is_a?(Battle::Move::SwitchOutTargetStatusMove))
        super
      end
      def pbEndOfMoveUsageEffect(user,targets,numHits,switchedBattlers)
        return if defined?(Battle::Move::SwitchOutUserDamagingMove) && is_a?(Battle::Move::SwitchOutUserDamagingMove)
        super
      end
    end

    # The scoped accessor is ONLY active during the native pbHealAmount
    # formula. Actual pool and native pbRecoverHP IVAR bounds remain multiplied.
    module RaidBossFormulaHP
      def totalhp
        @raid_record_formula_depth && @raid_record_formula_depth>0 ? @pokemon.raid_record_hp : super
      end
      # Only this cloned boss singleton sees this scope. Native Life Orb Proc
      # remains authoritative for actual hit/substitute/immunity/indirect
      # damage checks and native HP/callback sequence.
      # Current inspected compiled QA02 script array row 230 (id 811608)
      # is Battle_ItemEffects. Runtime labels compiler sections "Section230".
      # Verify actual loaded section bytes (or configured script archive) once
      # per cloned boss before accepting the precise Proc/call-site labels.
      def verify_native_lifeorb_section!
        return true if @raid_lifeorb_fingerprint_verified
        begin
          require "digest"
          require "digest/sha2"
        rescue LoadError => e
          raise NativeCombat::Unsupported,"native Life Orb SHA-256 verifier unavailable: #{e.message}"
        end
        rows=nil
        if defined?($RGSS_SCRIPTS) && $RGSS_SCRIPTS.is_a?(Array) && $RGSS_SCRIPTS[230].is_a?(Array)
          rows=$RGSS_SCRIPTS
        else
          config=File.binread("Game.ini")
          script_line=config.each_line.find { |line| line.match?(/^\s*Scripts\s*=/i) }
          raise NativeCombat::Unsupported,"native script archive not configured" unless script_line
          path=script_line.split("=",2)[1].strip.tr("\\","/")
          unless path=="Data/QA02Scripts.rxdata"
            raise NativeCombat::Unsupported,"unverified native script archive #{path.inspect}"
          end
          rows=load_data(path)
        end
        row=rows[230]
        unless row.is_a?(Array) && row[0]==811608 && row[1].to_s=="Battle_ItemEffects"
          raise NativeCombat::Unsupported,"native Life Orb section identity changed"
        end
        compressed_sha="136e443ee8e5c638ab5617c200343d399d1601787f9e58d4320a458e60a0d7cc"
        inflated_sha="a4eea093893b5c290776118a0800dff7b7ce05f5edd50e7b316832d5fc7fa17c"
        # RGSS may expose the evaluated source as row[3]. Prefer that when
        # available so an altered loaded source cannot pass via stale archive.
        bytes=(row[3].is_a?(String) && !row[3].empty?) ? row[3] : row[2]
        actual=bytes.is_a?(String) ? Digest::SHA256.hexdigest(bytes) : nil
        unless actual==compressed_sha || actual==inflated_sha
          raise NativeCombat::Unsupported,"native Life Orb section fingerprint mismatch #{actual.inspect}"
        end
        @raid_lifeorb_fingerprint_verified=true
      end
      def with_raid_lifeorb_scope
        previous=@raid_lifeorb_site
        begin
          if hasActiveItem?(:LIFEORB)
            handler=Battle::ItemEffects::AfterMoveUseFromUser[:LIFEORB]
            site=handler&.source_location
            # Verified current compiled Battle_ItemEffects: proc starts line
            # 1580; direct user.pbReduceHP(user.totalhp / 10) is line 1590.
            verify_native_lifeorb_section!
            unless site && ["Section230","Battle_ItemEffects"].include?(site[0]) && site[1]==1580
              raise NativeCombat::Unsupported,"unverified native Life Orb handler source #{site.inspect}"
            end
            @raid_lifeorb_site=[site[0],site[1]+10]
          end
          yield
        ensure
          @raid_lifeorb_site=previous
        end
      end
      def pbReduceHP(amount,*args)
        if @raid_lifeorb_site
          site=caller_locations(1,1).first
          if site && site.path==@raid_lifeorb_site[0] && site.lineno==@raid_lifeorb_site[1]
            unless amount==@totalhp/10
              raise NativeCombat::Unsupported,"Life Orb native recoil formula changed"
            end
            amount=@pokemon.raid_record_hp/10
          end
        end
        super(amount,*args)
      end
      def with_raid_record_hp_formula
        @raid_record_formula_depth=(@raid_record_formula_depth || 0)+1
        yield
      ensure
        @raid_record_formula_depth-=1
      end
    end
    module RaidBossHealAmount
      def pbHealAmount(user)
        user.with_raid_record_hp_formula { super(user) }
      end
    end
    RECORD_HP_HEAL_MOVES=[:RECOVER,:ROOST,:SLACKOFF,:SOFTBOILED,:MILKDRINK,
                          :HEALORDER,:SHOREUP,:SYNTHESIS,:MOONLIGHT,:MORNINGSUN].freeze

    # Hooks apply only to our owned context, before native HP application. They
    # preserve native calculation, immunity, crit, status and move callbacks.
    module MoveHooks
      def pbReduceDamage(user, target)
        ra = @battle.respond_to?(:raid_adapter) && @battle.raid_adapter
        if ra && target.index == 1 && ra.shield_active? && !user.index.odd?
          before = target.damageState.calcDamage
          if before && before > 0
            target.damageState.calcDamage = [1, (before * ra.shield_factor(user, self)).round].max
          end
        end
        super
      end
      def pbCalcDamageMultipliers(user,target,numTargets,type,baseDmg,multipliers)
        # Scripted spread uses number standing when the move was queued, even
        # if native accuracy/immunity/protection excludes eventual damage.
        if @battle.respond_to?(:raid_scripted_spread_count) &&
           @battle.raid_scripted_spread_count && user.index==1 && target.index.even?
          numTargets=@battle.raid_scripted_spread_count
        end
        super(user,target,numTargets,type,baseDmg,multipliers)
        ra = @battle.respond_to?(:raid_adapter) && @battle.raid_adapter
        return unless ra
        multipliers[:final_damage_multiplier] *= ra.cheer_factor(user,target)
      end
    end
    Battle::Move.prepend(MoveHooks) unless Battle::Move.ancestors.include?(MoveHooks)

    # This module is extended ONLY onto the cloned boss Pokemon. Native
    # calc_stats calculates ordinary species/form stats, then we restore raid
    # HP capacity and exact prior HP when unchanged (proportional if form changes).
    module RaidBossHP
      def enable_raid_hp!(multiplier)
        @blue_raid_multiplier = Integer(multiplier)
        @blue_raid_base_total = @totalhp
        @totalhp = @blue_raid_base_total * @blue_raid_multiplier
        @hp = @totalhp
      end
      def raid_record_hp; @blue_raid_base_total; end
      def raid_expected_total
        @blue_raid_base_total * @blue_raid_multiplier
      end
      def calc_stats(*args)
        return super unless @blue_raid_multiplier
        old_total = @totalhp
        old_hp = @hp
        raise NativeCombat::Unsupported, "invalid cloned boss HP" unless old_total > 0 && old_hp.between?(0,old_total)
        # Let the original stat routine see its own unmultiplied total. Its
        # intermediate HP reconciliation is not authoritative for the raid.
        @totalhp = @blue_raid_base_total
        @hp = old_hp == 0 ? 0 : [[(old_hp * @totalhp.to_f / old_total).round,1].max,@totalhp].min
        result = super
        @blue_raid_base_total = @totalhp
        @totalhp = raid_expected_total
        @hp = if old_hp == 0
          0
        elsif old_total == @totalhp
          old_hp
        else
          [[(old_hp * @totalhp.to_f / old_total).round,1].max,@totalhp].min
        end
        result
      end
    end

    attr_reader :battle, :presentation
    def initialize(boss:, participants:, profile:)
      raise ArgumentError, "four participant records required" unless participants.is_a?(Array) && participants.length == 4
      @profile = profile
      @presentation = Presentation.new
      @shield = false
      @shield_data = {}
      @cheer = Array.new(4) { { attack: 0, defense: 0 } }
      @cheer_active = Array.new(4) { {attack:false, defense:false} }
      @temporary_suppress = {}
      @collective_round = 0
      @restriction_pending=[]
      @rng = Random.new(Integer(read(profile,:seed,0)))
      records = participants.map do |record|
        p = read(record,:pokemon)
        t = read(record,:trainer)
        raise ArgumentError, "participant must supply native Pokemon and trainer" unless p.is_a?(Pokemon) && t
        [deep_copy(p), deep_copy(t)]
      end
      party = records.map(&:first)
      # Original raid entry starts selected Pokemon at full HP/PP/status.
      # Only the isolated cloned actors are healed, never source party records.
      party.each do |pkmn|
        pkmn.terastallized=false if pkmn.respond_to?(:terastallized=)
        pkmn.heal
        unless pkmn.hp==pkmn.totalhp && pkmn.status==:NONE &&
               pkmn.moves.all? { |m| m.pp==m.total_pp }
          raise Unsupported,"native raid entry healing failed for clone"
        end
      end
      trainers = records.map(&:last)
      raise ArgumentError, "boss must be Pokemon" unless boss.is_a?(Pokemon)
      enemy = deep_copy(boss)
      raise ArgumentError, "invalid hp multiplier" unless Integer(read(profile,:hp_multiplier)) > 0
      @boss_multiplier = Integer(read(profile,:hp_multiplier))
      # Real raid seed explicitly opts in; QA fixtures ordinary by default.
      @boss_starts_tera=read(profile,:boss_starts_tera,false)==true
      @boss_expected_tera_type=enemy.tera_type if @boss_starts_tera
      if enemy.respond_to?(:terastallized=)
        enemy.terastallized=@boss_starts_tera
      elsif @boss_starts_tera
        raise Unsupported,"native boss Terastalization setter unavailable"
      end
      enemy.heal
      enemy.calc_stats
      enemy.extend(RaidBossHP)
      enemy.enable_raid_hp!(@boss_multiplier)
      enemy.hp = enemy.totalhp
      @battle = Context.new(@presentation, party, enemy, trainers, Integer(read(profile,:seed,0)))
      @battle.raid_adapter = self
      @boss_expected_total = enemy.raid_expected_total
      @battle.prepare!
      b=battler(4)
      unless b.tera? == @boss_starts_tera
        raise Unsupported,"native boss initial Terastalization state differs from profile"
      end
      if @boss_starts_tera
        unless b.tera_type==@boss_expected_tera_type
          raise Unsupported,"native boss Tera type differs from seed"
        end
        if b.tera_type != :STELLAR && b.pbTypes(true) != [b.tera_type]
          raise Unsupported,"native boss defensive types differ from Tera type"
        end
      end
      assert_shared_hp!
    end
    def read(obj,key,default=nil)
      return default unless obj
      obj[key] || obj[key.to_s] || default
    end
    def deep_copy(obj)
      Marshal.load(Marshal.dump(obj))
    end
    def native_index(i)
      raise ArgumentError, "invalid actor index" unless i.is_a?(Integer) && (0..4).cover?(i)
      INDICES.fetch(i)
    end
    def battler(i); @battle.battlers.fetch(native_index(i)); end
    def hp(i); battler(i).hp; end
    def totalhp(i); battler(i).totalhp; end
    def fainted?(i); battler(i).fainted?; end
    def assert_shared_hp!
      b = battler(4)
      raise Unsupported, "boss HP recalculated by native form/stat update" unless b.totalhp == b.pokemon.raid_expected_total && b.pokemon.totalhp == b.totalhp
      raise Unsupported, "boss HP diverged" unless b.hp == b.pokemon.hp && b.hp.between?(0,b.totalhp)
    end
    def action(actor_index,move_index,target_index=4)
      raise ArgumentError,"boss must use boss_action" unless (0..3).cover?(actor_index)
      perform(actor_index,move_index,target_index)
    end
    def plan_round(actor_index,move_index,boss_reply:true)
      raise ArgumentError,"invalid raid lane" unless (0..3).cover?(actor_index)
      raise Unsupported,"cannot plan action for fainted participant" if fainted?(actor_index)
      raise Unsupported,"boss already fainted" if fainted?(4)
      a=native_index(actor_index)
      @battle.clear_raid_plan!
      boss_index=nil
      if boss_reply
        boss_index=@battle.with_raid_ai_lane(a) { choose_move(4) }
      end
      native=@battle.plan_raid_priority!(a,move_index,boss_index,boss_reply)
      {actor_index:actor_index,actor_move_index:move_index,
       boss_move_index:boss_index,boss_move_id:native[:boss_move_id],
       order:native[:order].map { |i| i==1 ? :boss : :actor },
       native_priority:native[:entries]}
    end

    # Explicit cancel available to scheduler if lane faints/round interrupted.
    def cancel_round_plan
      @battle.clear_raid_plan!
      true
    end

    def scripted_action(move_id,rng:)
      return {damage:0,hit:false,reason: :boss_unavailable} unless can_script_move?
      raise ArgumentError,"scripted move RNG required" unless rng.respond_to?(:rand)
      move_id=move_id.to_sym
      raise Unsupported,"scripted boss move unknown #{move_id}" unless GameData::Move.exists?(move_id)
      cancel_round_plan
      index=battler(4).moves.index { |m| m.id==move_id }
      move=index.nil? ? Battle::Move.from_pokemon_move(@battle,Pokemon::Move.new(move_id)) : battler(4).moves[index]
      move.pp=-1
      # Use actual native move target, including dynamic target type. Unsupported
      # classifications fail explicitly instead of converting to TACKLE or 1v1.
      type=move.pbTarget(battler(4)).id
      standing=(0..3).reject { |i| fainted?(i) }.sort
      single=nil
      spread=nil
      primary=nil
      case type
      when :NearFoe,:Foe,:NearOther,:Other,:RandomNearFoe
        return {damage:0,hit:false,reason: :no_standing_foes,target_type:type} if standing.empty?
        primary=standing.fetch(rng.rand(standing.length))
        single=native_index(primary)
      when :AllNearFoes,:AllFoes,:AllNearOthers,:AllBattlers
        return {damage:0,hit:false,reason: :no_standing_foes,target_type:type} if standing.empty?
        primary=standing.first
        spread=standing.length
      when :User,:None,:UserSide,:FoeSide,:BothSides,:AllAllies,:UserAndAllies,:UserOrNearAlly,:NearAlly
        primary=4
      else
        raise Unsupported,"unclassified scripted native target #{type} for #{move_id}"
      end
      before=(0..3).map { |i| hp(i) }
      result=@battle.with_scripted_targets(single:single,spread_count:spread) do
        perform(4,index.nil? ? move : index,primary)
      end
      after=(0..3).map { |i| hp(i) }
      deltas=before.zip(after).map { |h1,h2| [h1-h2,0].max }
      result.merge(target_type:type,target_index:primary,standing_count:standing.length,
                   target_hps:after,damage_by_actor:deltas,damage:deltas.sum,
                   hit:result[:hit] || deltas.any? { |d| d>0 })
    end

    def can_script_move?
      !fainted?(4) && ![:SLEEP,:FROZEN].include?(battler(4).status)
    end
    def boss_action(target_index,move_id=nil)
      raise ArgumentError,"boss must target active ally" unless (0..3).cover?(target_index)
      if move_id.is_a?(Integer)
        index = move_id
      elsif move_id.nil?
        index = @battle.with_raid_ai_lane(native_index(target_index)) { choose_move(4) }
      else
        index = battler(4).moves.index { |move| move.id == move_id.to_sym }
        # Scripted moves absent from normal moves have a separate native PP/accuracy
        # contract. Do not silently substitute a normal move or specialUsage.
        unless index
          raise Unsupported,"scripted boss move unknown: #{move_id}" unless GameData::Move.exists?(move_id.to_sym)
          index = Battle::Move.from_pokemon_move(@battle, Pokemon::Move.new(move_id.to_sym))
          index.pp = -1 # native pbReducePP ignores negative PP; normal accuracy remains
        end
      end
      # A planned reply or direct un-scripted reply is lane-local. Explicit
      # scripted extra move IDs retain native global target semantics.
      if move_id.nil? || move_id.is_a?(Integer) || @battle.raid_planned_choice?(1,index,native_index(target_index))
        @battle.with_ordinary_boss_target(native_index(target_index)) { perform(4,index,target_index) }
      else
        perform(4,index,target_index)
      end
    end
    def perform(actor,index,target)
      a = native_index(actor); t = native_index(target)
      before = hp(target)
      target_before = battler(target)
      old_status = target_before.status
      old_stages = target_before.stages.dup
      old_effects = target_before.effects.dup
      return { damage:0, hit:false, target_hp:before, reason: :fainted } if fainted?(actor) || fainted?(target)
      begin
        planned=@battle.raid_planned_choice?(a,index,t)
        @battle.pbClearChoice(a) unless planned
        if planned
          # Already registered with native priority in plan_round.
        elsif index.is_a?(Battle::Move) && actor == 4
          @battle.choices[a].replace([:UseMove,-1,index,t,0])
        elsif index == -1
          legal = battler(actor).moves.each_index.any? { |j| @battle.pbCanChooseMove?(a,j,false) }
          raise ArgumentError,"struggle unavailable" if legal
          @battle.pbAutoChooseMove(a,false)
        else
          raise ArgumentError,"move index invalid" unless index.is_a?(Integer) && index >= 0
          return { damage:0, hit:false, target_hp:before, reason: :unavailable } unless @battle.pbRegisterMove(a,index,false)
        end
        @battle.pbRegisterTarget(a,t)
        @battle.next_action!(a)
        choice = @battle.choices[a]
        if actor==4 && choice[2] && RECORD_HP_HEAL_MOVES.include?(choice[2].id)
          raise Unsupported,"native boss recovery formula not exposed for #{choice[2].id}" unless choice[2].respond_to?(:pbHealAmount,true)
          choice[2].extend(RaidBossHealAmount) unless choice[2].singleton_class.ancestors.include?(RaidBossHealAmount)
        end
        if actor==4
          battler(actor).with_raid_lifeorb_scope { battler(actor).pbUseMove(choice) }
        else
          battler(actor).pbUseMove(choice)
        end
        assert_shared_hp!
        state = battler(target).damageState
        damage = [before - hp(target),0].max
        target_changed = old_status != battler(target).status || old_stages != battler(target).stages || old_effects != battler(target).effects
        hit = !battler(actor).lastMoveFailed && !state.missed && !state.unaffected &&
              (damage > 0 || target_changed || (state.respond_to?(:totalHPLost) && state.totalHPLost > 0))
        { damage: damage, hit: hit, target_hp: hp(target), actor_hp: hp(actor),
          move: choice[2]&.id, native_index:a, native_target:t, status: battler(target).status }
      ensure
        observe_raid_faints!
        @battle.raid_consume_choice!(a)
        @battle.pbClearChoice(a)
      end
    end
    # Try native AI. Failure is explicit; no disguised random AI fallback.
    def choose_move(actor)
      a = native_index(actor)
      begin
        @battle.pbClearChoice(a)
        choice = @battle.native_choice(a)
        unless choice && choice[0] == :UseMove && choice[1].is_a?(Integer)
          raise Unsupported,"native AI did not register a move for actor #{actor}"
        end
        choice[1]
      ensure
        @battle.pbClearChoice(a)
      end
    end
    def boss_choose_move(target=nil); choose_move(4); end
    def revive(i)
      raise ArgumentError,"cannot revive raid boss" unless (0..3).cover?(i)
      b = battler(i)
      return false unless b.fainted?
      b.hp = b.totalhp
      b.status = :NONE
      b.statusCount = 0
      b.instance_variable_set(:@fainted,false)
      b.pbInitEffects(false)
      @temporary_suppress.delete(i)
      true
    end
    def shield(on,profile=nil)
      if on && !@shield
        b=battler(4)
        b.status=:NONE
        b.statusCount=0
        b.effects[PBEffects::Confusion]=0
      end
      @shield = !!on
      @shield_data = profile || read(@profile,:shield,{})
      true
    end
    def shield_active?; @shield; end
    def record_restriction_pending(id); @restriction_pending << id unless @restriction_pending.include?(id); end
    def pending_move_restrictions; @restriction_pending.dup; end
    def shield_factor(user,move)
      key = if !user.tera?
        :damage_pct_normal
      elsif move.calcType == user.tera_type
        :damage_pct_tera_matching
      else
        :damage_pct_tera_nonmatching
      end
      value = read(@shield_data,key)
      raise Unsupported,"missing shield damage field #{key}" if value.nil?
      Float(value)/100.0
    end
    def cheer(actor,kind,heal_percent:nil)
      raise ArgumentError,"invalid cheer actor" unless (0..3).cover?(actor)
      kind = kind.to_sym
      case kind
      when :attack, :defense
        4.times do |i|
          next if fainted?(i)
          remaining = @cheer[i][kind]
          @cheer[i][kind] = remaining > 0 ? [remaining+1,6].min : 3
          @cheer_active[i][kind] = true
        end
      when :heal
        pct = heal_percent || @rng.rand(20..100)
        4.times do |i|
          b = battler(i)
          next if b.fainted?
          b.pbRecoverHP([1,(b.totalhp*pct/100.0).round].max)
          b.status = :NONE
          b.statusCount = 0
        end
      else
        raise ArgumentError,"invalid cheer"
      end
      true
    end
    def cheer_factor(user,target)
      attack = user.index.even? && @cheer_active[user.index/2][:attack] ? 1.5 : 1.0
      defense = target.index.even? && @cheer_active[target.index/2][:defense] ? (1.0/1.5) : 1.0
      attack*defense
    end
    def reset_boss
      b = battler(4)
      b.stages.keys.each { |stat| b.stages[stat] = 0 if b.stages[stat] < 0 }
      b.status = :NONE
      b.statusCount = 0
      true
    end
    def reset_players
      4.times { |i| battler(i).stages.keys.each { |stat| battler(i).stages[stat] = 0 if battler(i).stages[stat] > 0 } }
      clear_cheers!
      4.times do |i|
        b=battler(i)
        next if b.fainted? || b.hasActiveItem?(:ABILITYSHIELD)
        unless b.respond_to?(:unstoppableAbility?,true)
          raise Unsupported,"native unstoppableAbility? unavailable; cannot safely suppress"
        end
        next if b.send(:unstoppableAbility?)
        # Respect pre-existing suppression; do not overwrite its eventual lifetime.
        next if @temporary_suppress.key?(i) || b.effects[PBEffects::GastroAcid]
        @temporary_suppress[i]=b.effects[PBEffects::GastroAcid]
        b.effects[PBEffects::GastroAcid]=true
      end
      true
    end
    def observe_raid_faints!
      4.times do |i|
        next unless fainted?(i)
        # KO zeros the cheer counter but the multiplier remains active.
        @cheer[i].keys.each { |kind| @cheer[i][kind]=0 }
      end
    end
    def clear_cheers!
      4.times do |i|
        @cheer[i].keys.each { |kind| @cheer[i][kind]=0; @cheer_active[i][kind]=false }
      end
    end
    def restore_raid_abilities!
      @temporary_suppress.each do |i, old|
        b=battler(i)
        b.effects[PBEffects::GastroAcid]=old unless b.fainted?
      end
      @temporary_suppress.clear
    end
    def end_raid_round(shield_imminent:false)
      @collective_round += 1
      pending=[]
      @battle.raid_early_collective_eor!(pending)
      observe_raid_faints!
      restore_raid_abilities! # source residual kind 16
      unless shield_imminent
        @battle.raid_late_collective_eor!(pending)
        4.times do |i|
          @cheer[i].keys.each do |kind|
            next if @cheer[i][kind]<=0
            @cheer[i][kind]-=1
            @cheer_active[i][kind]=false if @cheer[i][kind]==0
          end
        end
        @battle.raid_late_orbs!
      end
      observe_raid_faints!
      assert_shared_hp!
      {round:@collective_round,cheers:@cheer.map(&:dup),pending:pending.uniq,
       residual_native_pending:true,weather_terrain_native_pending:pending.include?(:boss_weather_hp_formula_unverified),
       shield_cutoff:shield_imminent}
    end
    def round_snapshot
      {round:@collective_round, cheers:@cheer.map(&:dup),
       cheer_active:@cheer_active.map(&:dup),
       suppressed:@temporary_suppress.keys.sort}
    end

    def can_terastal?(i)
      (0..3).cover?(i) && !fainted?(i) && battler(i).hasTera? && !battler(i).tera?
    end
    def tera(i)
      return false unless can_terastal?(i)
      b=battler(i)
      b.pokemon.terastallized = true
      b.pbUpdate(true)
      b.tera?
    end
    def snapshot
      { shield:@shield, actors: (0..4).map do |i|
          b=battler(i)
          { actor:i, native_index:b.index, species:b.species, hp:b.hp,totalhp:b.totalhp,
            status:b.status, tera:b.tera?, moves:b.moves.map { |m| { id:m.id,pp:m.pp } }, stages:b.stages.dup }
        end }
    end
  end
end















