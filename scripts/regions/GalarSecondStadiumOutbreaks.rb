# Signed host required. No integration pins, loader, battle, or transfer here.
module BlueGalarSecondStadiumOutbreaks
  PINS={}.freeze
  IDS={stow:7691,circhester_sword:7692,circhester_shield:7693,hammerlocke:7694}.freeze
  SITES={stow: :stow,circhester_sword: :circhester,circhester_shield: :circhester,hammerlocke: :hammerlocke}.freeze
  SPECIES={stow:{sword: :CONKELDURR,shield: :DUSKNOIR},circhester_sword:{sword: :GIGALITH},
      circhester_shield:{shield: :FROSLASS},hammerlocke:{sword: :HAXORUS,shield: :HAXORUS}}.transform_values(&:freeze).freeze
  AT=[15,14].freeze
  STAND=[15,15,8].freeze
  def self.publish!(cohort:,site:,digest:,signed_map:,story:,isolated:,verify_map:,driver:)
    return false if !IDS.key?(site)||(@contacts||{}).key?(site)||!PINS.key?(cohort)||PINS[cohort][site]!=[signed_map,digest]||
      !signed_map.is_a?(Integer)||!signed_map.between?(7000,7999)||
      !story.respond_to?(:second_stadium_outbreak)||!story.respond_to?(:event)||
      ![isolated,verify_map,driver].all?{|x|x.is_a?(Proc)}||isolated.call!=true
    (@contacts||={})[site]=Contact.new(site,signed_map,digest,story,isolated,verify_map,driver)
    true
  end
  def self.offer(site,interpreter)
    c=(@contacts||{})[site]
    c ? c.offer(interpreter) : false
  end
  # Class remains detached unless the signed local host publishes it above.
  class Contact
    def initialize(site,signed_map,digest,story,isolated,verify,driver)
      @site,@map_id=site,signed_map
      @digest,@story,@isolated,@verify,@driver=digest,story,isolated,verify,driver
    end
    def offer(i)
      return false if @busy||!actual_contact?(i)
      site=SITES[@site]
      return false unless site
      phase=@story.second_stadium_outbreak(site)
      return false unless phase.is_a?(Array)
      edition,species=phase
      return false unless SPECIES.fetch(@site)[edition]==species
      @busy=true
      invoked=true
      evidence=@driver.call(site,species,i)
      return false unless evidence.is_a?(Hash)&&evidence[:stadium]==site&&evidence[:species]==species&&evidence[:result]==1&&
        evidence[:native_dynamax_outbreak]==true&&@story.second_stadium_outbreak(site)==phase&&actual_contact?(i)
      @story.event(:second_stadium,evidence)==true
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
      id=IDS.fetch(@site)
      actor&&actor.equal?(m.events[id])&&actor.id==id&&actor.map_id==m.map_id&&
        actor.name=="GALAR_G07_SECOND_OUTBREAK_#{@site.to_s.upcase}"&&[actor.x,actor.y]==AT&&actor.trigger==0&&actor.list.equal?(i.instance_variable_get(:@list))
    end
  end
  private_constant :Contact
end
