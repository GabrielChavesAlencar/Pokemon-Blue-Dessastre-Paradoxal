# Signed host required. No integration pins, loader, battle, or transfer here.
module BlueGalarPlantPostgame
  PINS={}.freeze
  ID=7683
  NAME="GALAR_G07_PLANT_CHALLENGER".freeze
  AT=[20,10].freeze
  STAND=[20,11,8].freeze
  def self.publish!(cohort:,digest:,story:,isolated:,verify_map:,driver:)
    return false if @contact||!PINS.key?(cohort)||PINS[cohort]!=digest||
      !story.respond_to?(:plant_brother_role)||!story.respond_to?(:event)||
      ![isolated,verify_map,driver].all?{|x|x.is_a?(Proc)}||isolated.call!=true
    @contact=Contact.new(digest,story,isolated,verify_map,driver)
    true
  end
  def self.offer(interpreter)
    @contact ? @contact.offer(interpreter) : false
  end
  # Class remains detached unless the signed local host publishes it above.
  class Contact
    def initialize(digest,story,isolated,verify,driver)
      @digest,@story,@isolated,@verify,@driver=digest,story,isolated,verify,driver
    end
    def offer(i)
      return false if @busy||!actual_contact?(i)
      role=@story.plant_brother_role
      return false unless role==:shielbert_plant||role==:sordward_plant
      @busy=true
      invoked=true
      evidence=@driver.call(role,i)
      return false unless evidence.is_a?(Hash)&&evidence[:role]==role&&evidence[:result]==1&&
        evidence[:native_trainer_battle]==true&&@story.plant_brother_role==role&&actual_contact?(i)
      @story.event(:plant_brother,evidence)==true
    ensure
      @busy=false if invoked
    end
    private
    def actual_contact?(i)
      m=$game_map
      return false unless @isolated.call==true&&m&&m.map_id==BlueGalarPostgameStory::PLANT&&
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
