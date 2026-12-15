# Signed host required. No integration pins, loader, battle, or transfer here.
module BlueGalarHammerlockeRaihan
  PINS={}.freeze
  ID=7695
  NAME="GALAR_G05_HAMMERLOCKE_RAIHAN_ARENA".freeze
  AT=[17,10].freeze
  STAND=[17,11,8].freeze
  def self.publish!(cohort:,digest:,signed_map:,badge_story:,preflight:,isolated:,verify_map:,driver:)
    return false if @contact||!PINS.key?(cohort)||PINS[cohort]!=[signed_map,digest]||
      !signed_map.is_a?(Integer)||!signed_map.between?(7000,7999)||
      ![:battle_rules,:observe].all?{|f|badge_story.respond_to?(f)}||
      ![preflight,isolated,verify_map,driver].all?{|x|x.is_a?(Proc)}||isolated.call!=true
    @contact=Contact.new(signed_map,digest,badge_story,preflight,isolated,verify_map,driver)
    true
  end
  def self.offer(interpreter)
    @contact ? @contact.offer(interpreter) : false
  end
  # Class remains detached unless the signed local host publishes it above.
  class Contact
    def initialize(signed_map,digest,badge_story,preflight,isolated,verify,driver)
      @map_id=signed_map
      @digest,@badge_story,@preflight,@isolated,@verify,@driver=digest,badge_story,preflight,isolated,verify,driver
    end
    def offer(i)
      return false if @busy||!actual_contact?(i)
      @busy=true
      invoked=true
      entry=@preflight.call(i)
      return false unless actual_contact?(i)&&@badge_story.battle_rules(:raihan,entry)==["2v2"]
      expected=BlueGalarLateGymStory::TRACK.fetch(:raihan).first(3)
      evidence=@driver.call(:raihan,["2v2"].freeze,i)
      return false unless evidence.is_a?(Hash)&&evidence[:real_battle]==true&&evidence[:result]==1&&
        evidence[:real_double]==true&&evidence[:trainer]==expected&&evidence[:roster]==BlueGalarLateGymStory::TEAMS[:raihan]&&
        @badge_story.battle_rules(:raihan,entry)==["2v2"]&&actual_contact?(i)
      @badge_story.observe(:leader,:raihan,evidence)==true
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
