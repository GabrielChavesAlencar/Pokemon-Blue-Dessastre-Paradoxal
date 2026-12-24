# Android disposable QA only: dispose the battle scene's own remnants.
# Does not alter results, move effects in battle, battle timing, progress or saves.
module PaldeaQABattleSceneTeardown
  module EndScene
    def pbEndBattle(*args, **kwargs, &block)
      owned=BlueKalosAndroidBoot.owned? && $game_map && PaldeaIntegrated.approved?($game_map.map_id)
      vp=owned ? @viewport : nil
      battle=owned ? @battle : nil
      begin
        super
      ensure
        # Battle::Scene#pbStartBattle allocates this viewport itself; no map/UI
        # viewport, caller-owned scene, background bitmap or other battle is cleared.
        if vp && battle && @battle.equal?(battle) && @viewport.equal?(vp)
          count=0
          if @animations.is_a?(Array)
            @animations.dup.each do |a|
              next if !a || !a.respond_to?(:dispose) || (a.respond_to?(:disposed?) && a.disposed?)
              begin
                a.dispose
                count+=1
              rescue StandardError,ScriptError=>e
                Paldea02.fail_at("PALDEA_QA_BATTLE_ANIM_DISPOSE",e)
              end
            end
            @animations.clear
          end
          begin
            released=!vp.disposed?
            vp.dispose if released
            Paldea02.note("PALDEA_QA_BATTLE_OVERLAY_CLEANUP map=#{$game_map.map_id} left=#{count} viewport=#{released}")
          rescue StandardError,ScriptError=>e
            Paldea02.fail_at("PALDEA_QA_BATTLE_VIEWPORT_DISPOSE",e)
          end
        end
      end
    end
  end
  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? &&
      defined?(Battle::Scene) && Battle::Scene.method_defined?(:pbEndBattle)
    Battle::Scene.prepend(EndScene) unless Battle::Scene.ancestors.include?(EndScene)
    Paldea02.note("PALDEA_QA_BATTLE_OVERLAY_CLEANUP_BOUND")
    true
  end
end
PaldeaQABattleSceneTeardown.bind!
