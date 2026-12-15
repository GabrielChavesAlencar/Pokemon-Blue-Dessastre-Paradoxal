# Signed host required. No integration pins, loader, battle, or transfer here.
module BlueGalarTurffieldMilo
  PINS={}.freeze
  ID=7690
  NAME="GALAR_G03_TURFFIELD_MILO".freeze
  AT=[20,12].freeze
  STAND=[20,13,8].freeze
  def self.publish!(cohort:,digest:,signed_map:,badges:,isolated:,verify_map:,driver:)
    return false if @contact||!PINS.key?(cohort)||PINS[cohort]!=[signed_map,digest]||
      !signed_map.is_a?(Integer)||!signed_map.between?(7000,7999)||
      ![:mission?,:won?,:observe].all?{|f|badges.respond_to?(f)}||
      ![isolated,verify_map,driver].all?{|x|x.is_a?(Proc)}||isolated.call!=true
    @contact=Contact.new(signed_map,digest,badges,isolated,verify_map,driver)
    true
  end
  def self.offer(interpreter)
    @contact ? @contact.offer(interpreter) : false
  end
  # Class remains detached unless the signed local host publishes it above.
  class Contact
    def initialize(signed_map,digest,badges,isolated,verify,driver)
      @map_id=signed_map
      @digest,@badges,@isolated,@verify,@driver=digest,badges,isolated,verify,driver
    end
    def offer(i)
      return false if @busy||!actual_contact?(i)
      return false unless @badges.mission?(:milo)==true&&@badges.won?(:milo)!=true
      role=:milo
      @busy=true
      invoked=true
      evidence=@driver.call(role,i)
      return false unless evidence.is_a?(Hash)&&evidence[:result]==1&&evidence[:native_trainer_battle]==true&&
        evidence[:trainer]==BlueGalarFirstThreeGyms::TRAINERS[:milo]&&evidence[:roster]==BlueGalarFirstThreeGyms::TEAMS[:milo]&&
        @badges.mission?(:milo)==true&&@badges.won?(:milo)!=true&&actual_contact?(i)
      @badges.observe(:battle,:milo,evidence)==true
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
