# Signed host required. No integration pins, loader, battle, or transfer here.
module BlueGalarCirchesterLeaders
  PINS={}.freeze
  IDS={sword:7697,shield:7698}.freeze
  def self.event_name(edition); "GALAR_G05_CIRCHESTER_#{edition.to_s.upcase}_LEADER"; end
  AT=[17,10].freeze
  STAND=[17,11,8].freeze
  def self.publish!(cohort:,edition:,digest:,signed_map:,badge_story:,preflight:,isolated:,verify_map:,driver:)
    return false if !IDS.key?(edition)||(@contacts||{}).key?(edition)||!PINS.key?(cohort)||PINS[cohort][edition]!=[signed_map,digest]||
      !signed_map.is_a?(Integer)||!signed_map.between?(7000,7999)||
      ![:battle_rules,:observe].all?{|f|badge_story.respond_to?(f)}||
      ![preflight,isolated,verify_map,driver].all?{|x|x.is_a?(Proc)}||isolated.call!=true
    (@contacts||={})[edition]=Contact.new(edition,signed_map,digest,badge_story,preflight,isolated,verify_map,driver)
    true
  end
  def self.offer(edition,interpreter)
    c=(@contacts||{})[edition]
    c ? c.offer(interpreter) : false
  end
  # Class remains detached unless the signed local host publishes it above.
  class Contact
    def initialize(edition,signed_map,digest,badge_story,preflight,isolated,verify,driver)
      @edition,@map_id=edition,signed_map
      @digest,@badge_story,@preflight,@isolated,@verify,@driver=digest,badge_story,preflight,isolated,verify,driver
    end
    def offer(i)
      return false if @busy||!actual_contact?(i)
      @busy=true
      invoked=true
      entry=@preflight.call(i)
      return false unless entry.is_a?(Hash)&&entry[:native_trap_room_variant]==@edition&&entry[:real_courses]==[1,2,3]&&
        actual_contact?(i)&&@badge_story.battle_rules(:circhester,entry)==[]
      leader=BlueGalarLateGymStory::EDITION.fetch(@edition)
      expected=BlueGalarLateGymStory::TRACK.fetch(leader).first(3)
      evidence=@driver.call(leader,[].freeze,i)
      return false unless evidence.is_a?(Hash)&&evidence[:real_battle]==true&&evidence[:result]==1&&
        evidence[:trainer]==expected&&evidence[:roster]==BlueGalarLateGymStory::TEAMS.fetch(leader)&&
        @badge_story.battle_rules(:circhester,entry)==[]&&actual_contact?(i)
      @badge_story.observe(:leader,:circhester,evidence)==true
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
      actor&&actor.equal?(m.events[IDS.fetch(@edition)])&&actor.id==IDS.fetch(@edition)&&actor.map_id==m.map_id&&
        actor.name==BlueGalarCirchesterLeaders.event_name(@edition)&&[actor.x,actor.y]==AT&&actor.trigger==0&&actor.list.equal?(i.instance_variable_get(:@list))
    end
  end
  private_constant :Contact
end
