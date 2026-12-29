# Extra 21 signed map bodies; G6 candidate owns its original 19.
# No auto-bind. All runtime activation must occur only in approved QA clone first.
module MapIDGalarExtraGeometry
  BANK=:mapid_galar_complete_extra_roles
  ROOT="Data/blue-galar-complete-geometry"
  def self.data;MapIDGalarIntegratedData;end
  def self.ready?;@ready==true;end
  def self.context?;ready? && MapIDGalarG6Native.context?;end
  def self.owns?(id);data::MAPS.key?(id);end
  def self.body_sha(id);data::PINS["#{ROOT}/Map#{id}.rxdata"];end
  def self.old_candidates(id)
    list=[]
    [MapIDGalarFirstGym,MapIDGalarSecondGym,MapIDGalarThirdGym,MapIDGalarFourthGym,MapIDGalarFifthGym].each do |m|
      next unless m.const_defined?(:PINS,false)
      m.const_get(:PINS).each do |path,h|
        list<<{path:path,sha256:h} if path.end_with?("/Map#{id}.rxdata")
      end
    end
    if defined?(MapIDGalarEdges) && MapIDGalarEdges.const_defined?(:PINS,false)
      MapIDGalarEdges.const_get(:PINS).each{|p,h|list<<{path:p,sha256:h} if p.end_with?("/Map#{id}.rxdata")}
    end
    list.uniq
  end
  def self.verify_body(row,crypto)
    row && File.file?(row[:path]) && !File.symlink?(row[:path]) && crypto.sha256(File.binread(row[:path]))==row[:sha256]
  end
  def self.resolve_old_body(id,expected:nil,explicit:nil)
    crypto=BlueMapIDKalosStartSeal.crypto
    c=old_candidates(id)
    c<<explicit if explicit
    c=c.select{|r|(!expected || r[:sha256]==expected) && verify_body(r,crypto)}.uniq
    raise "old map pin absent/ambiguous #{id}" unless c.length==1
    c.first
  end
  def self.bind!(old_body_proofs:{})
    return true if ready?
    raise "G6 loader prerequisite" unless MapIDGalarG6Native.ready?
    raise "40 map ownership conflict" unless data::MAPS.count==21 && data::PINS.count==63 && (data::MAPS.keys & MapIDGalarG6NativeData::MAPS.keys).empty?
    crypto=BlueMapIDKalosStartSeal.crypto
    raise "extra payload seal" unless data::PINS.all?{|p,h|verify_body({path:p,sha256:h},crypto)}
    data::OLD_PINS.each{|id,h|resolve_old_body(id,expected:h,explicit:old_body_proofs[id])}
    idx=load_data("Data/MapInfos.rxdata")
    @bodies={};@roles={};@role_ids={};@infos={}
    data::MAPS.each do |id,row|
      rid=row.fetch("role")
      raise "extra map/role collision #{id}/#{rid}" if idx.key?(id) || File.exist?(sprintf("Data/Map%03d.rxdata",id)) || GameData::MapMetadata.exists?(id) || $data_tilesets[rid] || @role_ids.value?(rid)
      raw=File.binread("#{ROOT}/Map#{id}.rxdata");m=Marshal.load(raw);r=Marshal.load(File.binread("#{ROOT}/Role#{id}.rxdata"))
      raise "extra body #{id}" unless m.is_a?(RPG::Map) && [m.width,m.height,m.tileset_id]==[row["w"],row["h"],1] && m.events.empty?
      raise "extra role #{id}" unless r.is_a?(Array) && r.size==2 && r[0].nil? && r[1].is_a?(RPG::Tileset)&&r[1].id==1&&r[1].tileset_name==row["atlas"]
      r[1].id=rid;@bodies[id]=raw.freeze;@roles[id]=r[1];@role_ids[id]=rid
      info=RPG::MapInfo.new;info.name=row["name"];info.parent_id=0;info.order=(idx.values.map(&:order).max||0)+id;info.expanded=false;info.scroll_x=0;info.scroll_y=0
      @infos[id]=Marshal.dump(info).freeze
    end
    installed=[]
    begin
      data::MAPS.each do |id,r|
        GameData::MapMetadata.register(id:id,real_name:r["name"],outdoor_map:!r["interior"],announce_location:true,can_bicycle:!r["interior"],
          wild_battle_BGM:MapIDGalarMusic::WILD,trainer_battle_BGM:MapIDGalarMusic::TRAINER,wild_victory_BGM:MapIDGalarMusic::WILD_WIN,trainer_victory_BGM:MapIDGalarMusic::TRAINER_WIN)
        installed<<id
      end
      Object.prepend(Loader);Game_Map.prepend(Engine);Game_Player.prepend(LocalMove);BlueMapIDRegionalPrologue.singleton_class.prepend(IndexFilter)
      BlueMusic.singleton_class.prepend(MapMusic) if defined?(BlueMusic)
      @ready=true
    rescue StandardError,ScriptError
      installed.each{|id|GameData::MapMetadata::DATA.delete(id)}
      raise
    end
    true
  end
  def self.body(id)
    m=Marshal.load(@bodies.fetch(id));m.tileset_id=@role_ids.fetch(id);m
  end
  def self.add_infos(idx)
    return idx unless context? && idx.is_a?(Hash) && data::MAPS.none?{|id,_|idx.key?(id)}
    idx.merge(@infos.transform_values{|raw|Marshal.load(raw)})
  end
  module Loader
    def load_data(path)
      key=path.is_a?(String) ? path.tr("\\","/").sub(%r{\A\./},"") : nil
      if MapIDGalarExtraGeometry.context? && (m=key&.match(%r{\AData/Map(\d+)\.rxdata\z})) && MapIDGalarExtraGeometry.owns?(m[1].to_i)
        return MapIDGalarExtraGeometry.body(m[1].to_i)
      end
      v=super
      key=="Data/MapInfos.rxdata" ? MapIDGalarExtraGeometry.add_infos(v) : v
    end
    private :load_data
  end
  module IndexFilter
    def exact_world?(idx)
      data=MapIDGalarExtraGeometry.data
      if MapIDGalarExtraGeometry.ready? && idx.is_a?(Hash) && data::MAPS.all?{|id,r|idx[id] && idx[id].name==r["name"]}
        return super(idx.reject{|id,_|data::MAPS.key?(id)})
      end
      super
    end
  end
  def self.borrow(id)
    return yield unless context? && owns?(id)
    rows=$data_tilesets;old=Thread.current[BANK]
    return yield if old && old[0].equal?(rows)&&old[1]==id
    raise "extra private role conflict" unless rows.is_a?(Array)&&rows[@role_ids[id]].nil?&&@roles[id]
    rows.singleton_class.prepend(RoleBank) unless rows.singleton_class.ancestors.include?(RoleBank)
    Thread.current[BANK]=[rows,id]
    begin;yield;ensure;Thread.current[BANK]=old;end
  end
  def self.role(rows,args)
    s=Thread.current[BANK];s && s[0].equal?(rows) && args==[@role_ids[s[1]]] ? @roles[s[1]] : nil
  end
  module RoleBank
    def [](*args);MapIDGalarExtraGeometry.role(self,args)||super;end
  end
  module Engine
    def setup(id,*args,&block)
      r=MapIDGalarExtraGeometry.borrow(id){super(id,*args,&block)}
      MapIDGalarExtraGeometry.inject(self,id) unless instance_variable_get(:@blue_lab_terrain_probe)
      r
    end
    def updateTileset(*args,&block);MapIDGalarExtraGeometry.borrow(@map_id){super(*args,&block)};end
  end
  def self.portal_rows(mid);data::PORTALS.select{|r|r["map"]==mid};end
  def self.inject(map,id)
    return unless context?
    portal_rows(id).each do |r|
      e=map.events[r["eid"]];name="Galar Extra portal #{r['eid']}"
      if e
        raise "extra portal event identity" unless e.name==name && [e.x,e.y]==r["cap"]
        next
      end
      raise "extra portal occupied #{id}/#{r['eid']}" unless MapIDGalarFirstGym.event(map,id,r["eid"],r["cap"],name,"MapIDGalarExtraGeometry.cross(self)",nil,1)
    end
  end
  def self.guard?(g)
    return true if g.nil?
    return MapIDGalarSixthEighthGyms.water_mode? if g=="water_bike"
    return false unless defined?(MapIDGalarFinaleMount) && MapIDGalarFinaleMount.mounted?
    # Cycle repair (no source file edit): post-game return to Plant Arrival is
    # allowed when the unlock action itself is eligible. Platform stays locked
    # until real Yamper door witness. Source gate_allowed? otherwise unchanged.
    if g=="plant_arrival" && MapIDGalarFinale.progress.fetch(:next_actions,[]).include?(:post_plant_unlock)
      return true
    end
    MapIDGalarFinale.gate_allowed?(g.to_sym)
  end
  def self.final_gate_key(r)
    MapIDGalarIntegratedData::GATE_BINDINGS.find{|_,b|b["map_id"]==r["map"] && b["event_id"]==r["eid"]}&.first
  end
  def self.contact?(i,r)
    id=r["map"];eid=r["eid"];name="Galar Extra portal #{eid}"
    return true if MapIDGalarFirstGym.contact(i,id,eid,r["cap"],name) && [$game_player.x,$game_player.y,$game_player.direction]==[*r["stand"],r["direction"]]
    # Door witness legitimately opens a native through page. Accept touch only
    # if actual move originated at the exact signed stance and entered cap.
    e=$game_map.events[eid]
    i.equal?(pbMapInterpreter) && i.instance_variable_get(:@event_id)==eid && e && e.name==name && [e.x,e.y]==r["cap"] && e.through &&
      @step_attempt==[id,*r["stand"],r["direction"]] && [$game_player.x,$game_player.y]==r["cap"]
  end
  def self.cross(i)
    return false unless context? && $game_map && $game_player && $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring && !@busy
    id=$game_map.map_id;eid=i.instance_variable_get(:@event_id);r=portal_rows(id).find{|x|x["eid"]==eid}
    return false unless r && contact?(i,r)
    key=final_gate_key(r)
    if key && defined?(MapIDGalarFinaleMount) && MapIDGalarFinaleMount.mounted?
      result=MapIDGalarFinaleMount.gate_before_transfer(i,key.to_sym)
      return true if result==:advanced # monorail already transported via driver
      return false unless [:continue_transfer,:already_done].include?(result)
    end
    options=r["destinations"].select{|x|guard?(x["guard"])}
    return false if options.empty?
    if options.size>1
      names=options.map{|x|id=x["target"][0];d=data::MAPS[id];d ? d["name"] : "Retornar"}+["Cancelar"]
      choice=pbMessage("Para onde deseja ir?",names,names.length)
      return false unless choice.is_a?(Integer) && choice<options.size && choice>=0
      selected=options[choice]
    else
      selected=options.first
    end
    travel(selected["target"],selected["mode"]=="water_seam")
  end
  def self.travel(target,water=false)
    return false if @busy
    return false if water && (!MapIDGalarSixthEighthGyms.water_mode? || !MapIDGalarG6Native.water_ride_active?)
    return false unless MapIDGalarG6Native.passable_arrival?(target,water)
    @busy=true
    begin
      pbFadeOutIn{BlueRegionTravel.move_to(target)}
      ok=[$game_map.map_id,$game_player.x,$game_player.y]==target.first(3)
      if ok
        @arrival_lock=[target[0],target[1],target[2]]
        MapIDGalarG6Native.update_vehicle
      end
      ok
    ensure
      @busy=false
    end
  end
  def self.before_move(player,d)
    return unless context? && player.equal?($game_player) && $game_map
    @step_attempt=[$game_map.map_id,player.x,player.y,d]
  end
  def self.after_move(player,old)
    return unless context? && player.equal?($game_player) && $game_map && !@busy
    now=[$game_map.map_id,player.x,player.y]
    return if now==old # only actual movement onto signed seam
    if @arrival_lock
      return if now==@arrival_lock
      @arrival_lock=nil
    end
    return if now[0]!=old[0] # transfer already happened in native portal
    choices=data::LOCAL_SEAMS.select{|r|r["src"]==now[0] && r["cell"]==now[1,2] && guard?(r["guard"])}
    return if choices.empty?
    return if choices.size>1 # unresolved seam alias must not select silently
    r=choices.first
    return if r["mode"]=="water_seam" && (!MapIDGalarSixthEighthGyms.water_mode? || !MapIDGalarG6Native.water_ride_active?)
    travel(r["target"],r["target_mode"]=="water_seam")
  end
  module LocalMove
    def move_generic(d,*a,&b)
      if MapIDGalarExtraGeometry.context? && equal?($game_player)
        old=[$game_map.map_id,x,y]
        MapIDGalarExtraGeometry.before_move(self,d)
        r=super
        MapIDGalarExtraGeometry.after_move(self,old)
        return r
      end
      super
    ensure
      MapIDGalarExtraGeometry.instance_variable_set(:@step_attempt,nil)
    end
  end
  MAP_FALLBACK={7035=>46,7036=>52,7037=>38,7138=>52,7139=>55,7140=>38,7141=>27,7142=>27,7143=>38,7144=>38,7145=>46,7146=>46}.freeze
  module MapMusic
    def apply_map(game_map)
      r=super
      if MapIDGalarExtraGeometry.context? && MapIDGalarExtraGeometry.owns?(game_map.map_id)
        row=entry("map",game_map.map_id)
        unless row && ["mute","custom"].include?(row[1])
          m=game_map.instance_variable_get(:@map)
          track=MAP_FALLBACK[game_map.map_id]||28
          a=MapIDGalarMusic.audio(MapIDGalarMusic.code(track))
          if m;m.autoplay_bgm=true;m.bgm=a || RPG::AudioFile.new("",100,100);end
        end
      end
      r
    end
  end
end

