# BW1 demonstration. Calls the donor's actual battle scene and Poke Ball engine.
# The battle never runs the normal end-of-battle awards or storage flow.
module BlueUnovaCaptureDemo
  class Scene < Battle::Scene
    attr_reader :throw_animated, :success_animated

    def pbThrow(*args)
      super
      @throw_animated=true
    end

    def pbThrowSuccess(*args)
      super
      @success_animated=true
    end
  end

  def self.run
    return false if @running || !$player || !$PokemonStorage || !$bag || !$stats || !$PokemonGlobal
    @running=true
    originals=[$player,$PokemonStorage,$bag,$stats,$PokemonGlobal]
    scene=nil
    began=false
    begin
      # Work on the same serializable engine types as a save, but never write files.
      $player,$PokemonStorage,$bag,$stats,$PokemonGlobal=Marshal.load(Marshal.dump(originals))
      $player.name="Juniper"
      partner=Pokemon.new(:MINCCINO,7)
      target=Pokemon.new(:PATRAT,2)
      $player.party.replace([partner])
      target.hp=1
      target.status=:SLEEP
      scene=Scene.new
      battle=Battle.new(scene,[partner],[target],[$player],nil)
      battle.backdrop="field"
      battle.backdropBase="field"
      battle.internalBattle=false
      def battle.pbGainExp(*); end
      def battle.pbStorePokemon(*); raise "capture demonstration attempted storage"; end
      def battle.pbRecordAndStoreCaughtPokemon(*); raise "capture demonstration attempted recording"; end
      sendouts=battle.send(:pbSetUpSides)
      scene.pbStartBattle(battle)
      began=true
      battle.send(:pbStartBattleSendOut,sendouts)
      battle.pbThrowPokeBall(1,:POKEBALL,255,true)
      caught=battle.instance_variable_get(:@caughtPokemon)
      caught.is_a?(Array) && caught.size==1 && caught[0].equal?(target) &&
        battle.decision==4 && scene.throw_animated && scene.success_animated
    ensure
      begin
        scene.pbEndBattle(0) if scene && began
      ensure
        $player,$PokemonStorage,$bag,$stats,$PokemonGlobal=originals
        @running=false
      end
    end
  end
end
