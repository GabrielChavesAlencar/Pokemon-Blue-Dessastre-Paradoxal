# Prepared city-contact verifier for the Hulbury story sequence.
# This file never mounts events, registers engine hooks, or opens the wet
# restaurant entrance. A reviewed host must supply the live map attestation
# and the assigned Action IDs after matching the signed exterior.
require "digest"
require "json"

module BlueGalarHulburyNativeContacts
  SCHEMA="mapid-galar-g03-hulbury-exterior-contacts-v1".freeze
  SIZE=[56,50].freeze
  MAP=7004
  DIRS={2=>[0,1].freeze,4=>[-1,0].freeze,6=>[1,0].freeze,8=>[0,-1].freeze}.freeze
  KEYS=[:hop_after_nessa,:nessa_lighthouse].freeze
  EXPECTED={
    hop_after_nessa:["stadium","water_badge","GALAR_HULBURY_HOP_AFTER_NESSA"].map(&:freeze).freeze,
    nessa_lighthouse:["lighthouse","arrived_from_route5","GALAR_HULBURY_NESSA_LIGHTHOUSE"].map(&:freeze).freeze
  }.freeze

  def self.prepare(payload:,pin:,actor_ids:,verify_map:,owner:,arrival:,water_badge:,dialogue:,outer_ready:,attest_lunch:nil)
    return nil unless payload.is_a?(String)&&payload.bytesize.between?(1,8192)&&hex?(pin)&&
      Digest::SHA256.hexdigest(payload)==pin&&actor_ids.is_a?(Hash)&&actor_ids.keys.sort==KEYS&&
      actor_ids.values.uniq.size==KEYS.size&&actor_ids.values.all?{|id|id.is_a?(Integer)&&id.positive?}&&
      defined?(BlueGalarHulburyStory)&&(attest_lunch.nil?||attest_lunch.is_a?(Proc))&&
      [verify_map,owner,arrival,water_badge,dialogue,outer_ready].all?{|v|v.is_a?(Proc)}
    row=JSON.parse(payload)
    return nil unless row.is_a?(Hash)&&row.keys.sort==%w[atlas_sha256 contacts installer main_walk map map_sha256 native restaurant_active role_sha256 schema size]&&
      row["schema"]==SCHEMA&&row["map"]==MAP&&row["size"]==SIZE&&row["main_walk"]==67&&
      row["native"]==false&&row["installer"]==false&&row["restaurant_active"]==false&&
      %w[map_sha256 role_sha256 atlas_sha256].all?{|k|hex?(row[k])}&&
      row["contacts"].is_a?(Hash)&&row["contacts"].keys.sort==KEYS.map(&:to_s)
    seats=KEYS.to_h do |key|
      spec=row["contacts"][key.to_s]
      frontage,gate,event_name=EXPECTED.fetch(key)
      return nil unless spec.is_a?(Hash)&&spec.keys.sort==%w[action_active actor event_id event_name facing requires role stand]&&
        spec["role"]==frontage&&spec["requires"]==gate&&spec["event_name"]==event_name&&
        spec["event_id"].nil?&&spec["action_active"]==false&&point?(spec["actor"])&&point?(spec["stand"])&&
        DIRS.key?(spec["facing"])&&spec["stand"].zip(DIRS.fetch(spec["facing"])).map{|x,d|x+d}==spec["actor"]
      [key,{actor:spec["actor"].freeze,stand:spec["stand"].freeze,facing:spec["facing"],
          event_id:actor_ids.fetch(key),event_name:event_name}.freeze]
    end.freeze
    return nil unless seats.values.flat_map{|v|v.values_at(:actor,:stand)}.uniq.size==4
    geometry=row.values_at("map_sha256","role_sha256","atlas_sha256").map(&:freeze).freeze
    Controller.new(seats,geometry,verify_map,owner,arrival,water_badge,dialogue,outer_ready,attest_lunch)
  rescue StandardError
    nil
  end

  def self.hex?(s);s.is_a?(String)&&s.match?(/\A[a-f0-9]{64}\z/);end
  def self.point?(p);p.is_a?(Array)&&p.size==2&&p.zip(SIZE).all?{|v,n|v.is_a?(Integer)&&v>=0&&v<n};end
  private_class_method :hex?,:point?

  # The mounted scratch host owns publication. Without it, authored
  # Action pages remain inert and never run dialogue or story state.
  def self.publish!(controller)
    return false unless !@controller && controller.is_a?(Controller)
    @controller=controller
    true
  end

  def self.interact!(key,interpreter)
    @controller ? @controller.interact!(key,interpreter) : :blocked
  end

  def self.record_lunch!(receipt)
    @controller&&@controller.record_lunch!(receipt)==true
  end
  def self.story_allowed?(role)
    @controller&&@controller.story_allowed?(role)==true
  end

  class Controller
    def initialize(seats,geometry,verify,owner,arrival,badge,dialogue,ready,attest_lunch)
      @seats,@geometry,@verify,@owner,@arrival,@badge,@dialogue,@ready=seats,geometry,verify,owner,arrival,badge,dialogue,ready
      @pending=nil
      @busy=false
      @lunch=attest_lunch
      @story=BlueGalarHulburyStory.bind(owner:method(:current_owner).to_proc,arrival:arrival,water_badge:badge,
        contact:->(key,proof,id){
          if key==:rose_and_sonia_lunch
            next @lunch&&$game_map&&proof.frozen?&&proof[:map]==$game_map.map_id&&
              proof[:role]==:captains_table&&@lunch.call(proof,id)==true
          end
          claim=@pending
          claim && claim[0]==key && claim[1].equal?(proof) && same_owner?(claim[2],id) &&
            physical?(key,claim[3]) && same_objects?(claim[4])
        })
    end

    def mission_entry_ready?;@story.allow?(:stadium_mission)==true;end
    # This only hands off a story prerequisite. Restaurant map/entry is not
    # signed yet; no call here should be used as a transfer or Mine No. 2 gate.
    def lunch_prerequisite?;@story.allow?(:captains_table)==true;end
    def story_allowed?(role);@story.allow?(role)==true;end
    def record_lunch!(receipt)
      return false if @busy||!@lunch
      @story.record!(:rose_and_sonia_lunch,receipt)==true
    end

    def interact!(key,i)
      return :blocked if @busy||!@seats.key?(key)
      id=current_owner
      return :blocked unless id&&physical?(key,i)&&available?(key,id)
      live=[$game_map,$game_player,$game_system,i.get_self].freeze
      @busy=true
      begin
        return :incomplete unless @dialogue.call(key,i,id)==true
        return :blocked unless same_owner?(id,current_owner)&&same_objects?(live)&&physical?(key,i)&&available?(key,id)
        proof={owner:id[2],starter:id[3],completed:true}.freeze
        @pending=[key,proof,id,i,live].freeze
        @story.record!(key,proof)==true ? :progressed : :blocked
      ensure
        @pending=nil
        @busy=false
      end
    end

    private
    def current_owner
      return nil unless @ready.call==true&&defined?(BlueRegions)&&BlueRegions.snapshot&.fetch("current",nil)=="GALAR"
      id=@owner.call
      return nil unless id.is_a?(Array)&&id.size==4&&$PokemonGlobal&&$player&&
        $PokemonGlobal.equal?(id[0])&&$player.equal?(id[1])&&$player.id.eql?(id[2])&&
        id[2].is_a?(Integer)&&id[3].is_a?(Integer)&&id[3].between?(0,0xffff_ffff)
      id.dup.freeze
    end
    def available?(key,id)
      if key==:nessa_lighthouse
        !mission_entry_ready?&&@arrival.call(id)==true
      else
        @story.allow?(:hop_briefing)==true&&@badge.call(id)==true
      end
    end
    def physical?(key,i)
      row=@seats.fetch(key)
      map=$game_map; avatar=$game_player; sys=$game_system; temp=$game_temp
      return false unless map&&[map.map_id,map.width,map.height]==[MAP,*SIZE]&&avatar&&sys&&temp&&
        !temp.in_battle&&!temp.player_transferring&&i&&i.equal?(sys.map_interpreter)&&i.running?&&
        [avatar.x,avatar.y,avatar.direction]==[*row[:stand],row[:facing]]&&
        @verify.call(map,@geometry,@seats)==true
      actor=map.events[row[:event_id]]
      !!(actor&&actor.id==row[:event_id]&&actor.map_id==MAP&&actor.name==row[:event_name]&&
        [actor.x,actor.y]==row[:actor]&&actor.trigger==0&&actor.equal?(i.get_self)&&
        actor.list.equal?(i.instance_variable_get(:@list)))
    end
    def same_owner?(before,now)
      now&&before[0].equal?(now[0])&&before[1].equal?(now[1])&&before[2,2].eql?(now[2,2])
    end
    def same_objects?(v)
      $game_map.equal?(v[0])&&$game_player.equal?(v[1])&&$game_system.equal?(v[2])&&
        $game_map.events[v[3].id].equal?(v[3])
    end
  end
  private_constant :Controller
end
