# Signed host required. No integration pins, loader, battle, or transfer here.
module BlueGalarBallonleaPostgame
  PINS={}.freeze
  # Battle data is detached, not loaded by the public campaign package.
  PARTY=[[:MAWILE,61,0],[:GARDEVOIR,61,0],[:RAPIDASH,62,1],[:HATTERENE,63,0]].map(&:freeze).freeze
  ID=7685
  NAME="GALAR_G07_BALLONLEA_BEDE".freeze
  AT=[15,12].freeze
  STAND=[15,13,8].freeze
  def self.publish!(cohort:,digest:,signed_map:,story:,isolated:,verify_map:,driver:)
    return false if @contact||!PINS.key?(cohort)||PINS[cohort]!=[signed_map,digest]||
      !signed_map.is_a?(Integer)||!signed_map.between?(7000,7999)||
      !story.respond_to?(:ballonlea_bede_role)||!story.respond_to?(:event)||
      ![isolated,verify_map,driver].all?{|x|x.is_a?(Proc)}||isolated.call!=true
    @contact=Contact.new(signed_map,digest,story,isolated,verify_map,driver)
    true
  end
  def self.offer(interpreter)
    @contact ? @contact.offer(interpreter) : false
  end
  # Class remains detached unless the signed local host publishes it above.
  class Contact
    def initialize(signed_map,digest,story,isolated,verify,driver)
      @map_id=signed_map
      @digest,@story,@isolated,@verify,@driver=digest,story,isolated,verify,driver
    end
    def offer(i)
      return false if @busy||!actual_contact?(i)
      role=@story.ballonlea_bede_role
      return false unless role==:ballonlea_postgame_bede
      @busy=true
      invoked=true
      evidence=@driver.call(role,i)
      return false unless evidence.is_a?(Hash)&&evidence[:role]==role&&evidence[:result]==1&&
        evidence[:native_trainer_battle]==true&&evidence[:native_opponent_party]==PARTY&&@story.ballonlea_bede_role==role&&actual_contact?(i)
      @story.event(:ballonlea_bede,evidence)==true
    ensure
      @busy=false if invoked
    end
    private
    def actual_contact?(i)
      m=$game_map
      return false unless @isolated.call==true&&m&&m.map_id==@map_id&&
        @verify.call(m,@digest)==true&&$game_player&&[$game_player.x,$game_player.y,$game_player.direction]==STAND&&
        $game_temp&&!$game_temp.in_battle&&!$game_temp.player_transferring&&
        i&&$game_system&&i.equal?($game_system.map_interpreter)&&i.running?
      actor=i.get_self
      actor&&actor.equal?(m.events[ID])&&actor.id==ID&&actor.map_id==m.map_id&&
        actor.name==NAME&&[actor.x,actor.y]==AT&&actor.trigger==0&&actor.list.equal?(i.instance_variable_get(:@list))
    end
  end
  private_constant :Contact
end
