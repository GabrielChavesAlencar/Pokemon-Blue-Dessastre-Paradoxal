# Apply only to the real animated Patrat lesson in the private BW1 overlay.
module BlueUnovaRoute1Demo
  MAX_THROWS=5

  module TutorialThrows
    def pbThrowPokeBall(idx,ball,rate=nil,show_player=false)
      return super unless idx==1 && ball==:POKEBALL && !trainerBattle?
      result=nil
      MAX_THROWS.times do
        result=super(idx,ball,rate,show_player)
        break if decision!=0 || !Array(instance_variable_get(:@caughtPokemon)).empty?
      end
      result
    end
  end

  module OwnScene
    def pbStartBattle(battle)
      battle.extend(TutorialThrows)
      super
    end
  end

  def self.install
    scene=BlueUnovaCaptureDemo::Scene
    scene.prepend(OwnScene) unless scene.ancestors.include?(OwnScene)
  end
end
