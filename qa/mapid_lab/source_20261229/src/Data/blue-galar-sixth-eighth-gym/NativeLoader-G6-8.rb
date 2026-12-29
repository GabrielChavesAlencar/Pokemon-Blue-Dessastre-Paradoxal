# G6-8 signed native loader candidate. Explicit bind only, after G5.
# Requires MapIDGalarG6NativeData generated from final geometry batches.
module MapIDGalarG6Native
  BANK=:mapid_galar_g6_8_roles
  MAP_ROOT="Data/blue-galar-complete-geometry"
  DIRECTION={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  class << self
    attr_reader :host
  end
  def self.data;MapIDGalarG6NativeData;end
  def self.ready?;@ready==true;end
  def self.context?;ready? && MapIDGalarFifthGym.context?;end
  def self.map_owned?(id);data::MAPS.key?(id);end
  def self.map_info(id);data::MAPS[id];end
  def self.map_body_sha(id)
    path="#{MAP_ROOT}/Map#{id}.rxdata"
    data::PINS[path] || data::OLD_PINS[id]
  end
  def self.portal_rows(mid);data::PORTALS.select{|a|a["map"]==mid};end
  def self.body(id)
    m=Marshal.load(@bodies.fetch(id));m.tileset_id=@role_ids.fetch(id);m
  end
  def self.bind!(badge6:, champion_milestone:, preferred_format:, music: nil, map_music: nil, finale_portal: nil, shared_portal: nil, refresh_sprite: nil, detector: nil, maze_clear: nil)
    return true if ready?
    raise "G5 bind required" unless MapIDGalarFifthGym.ready? && MapIDGalarDynamax.ready?
    raise "missing complete geometry" unless data::MAPS.size==19 && data::PINS.size==57
    raise "Game_Player.move_generic unavailable" unless Game_Player.method_defined?(:move_generic) || Game_Player.private_method_defined?(:move_generic)
    crypto=BlueMapIDKalosStartSeal.crypto
    raise "G6-8 asset mismatch" unless data::PINS.all?{|p,h|File.file?(p) && !File.symlink?(p) && crypto.sha256(File.binread(p))==h}
    raise "old map seal mismatch" unless data::OLD_PINS.all?{|id,h|p="Data/blue-galar-fourth-gym/Map#{id}.rxdata";File.file?(p) && crypto.sha256(File.binread(p))==h}
    idx=load_data("Data/MapInfos.rxdata")
    @bodies={};@roles={};@infos={};@role_ids={};@mask={};@water={};@hazards={}
    data::MAPS.each do |id,row|
      rid=Integer(row.fetch("role"));atlas=row.fetch("atlas")
      raise "G6 map conflict #{id}" if idx.key?(id) || File.file?(sprintf("Data/Map%03d.rxdata",id)) || GameData::MapMetadata.exists?(id) || $data_tilesets[rid]
      raw=File.binread("#{MAP_ROOT}/Map#{id}.rxdata");m=Marshal.load(raw)
      r=Marshal.load(File.binread("#{MAP_ROOT}/Role#{id}.rxdata"))
      raise "G6 body #{id}" unless m.is_a?(RPG::Map) && [m.width,m.height,m.tileset_id]==[row["w"],row["h"],1] && m.events.empty?
      raise "G6 role #{id}" unless r.is_a?(Array) && r.size==2 && r[0].nil? && r[1].is_a?(RPG::Tileset)&&r[1].id==1&&r[1].tileset_name==atlas
      raise "duplicate role" if @role_ids.value?(rid)
      r[1].id=rid;@roles[id]=r[1];@role_ids[id]=rid;@bodies[id]=raw.freeze
      info=RPG::MapInfo.new;info.name=row.fetch("name");info.parent_id=0;info.order=(idx.values.map(&:order).max||0)+id;info.expanded=false;info.scroll_x=0;info.scroll_y=0
      @infos[id]=Marshal.dump(info).freeze
    end
    data::MASKS.each do |id,mask|
      @mask[id]=mask["walk"].each_with_object({}){|xy,h|h[xy.freeze]=true};@water[id]=mask["water"].each_with_object({}){|xy,h|h[xy.freeze]=true};@hazards[id]=mask["hazard"].each_with_object({}){|xy,h|h[xy.freeze]=true}
    end
    data::CATALOG.fetch("rows").each do |r|
      raise "missing trainer type #{r['trainer_type']}" unless GameData::TrainerType.exists?(r.fetch("trainer_type").to_sym)
      r.fetch("party").each do |pk|
        raise "native species #{pk['species_symbol']}" unless GameData::Species.exists?(pk["species_symbol"].to_sym)
        raise "native moves #{r['id']}" unless pk["moves"].all?{|mv|GameData::Move.exists?(mv.to_sym)}
        raise "native item #{r['id']}" if pk["held_item"] && !GameData::Item.exists?(pk["held_item"].to_sym)
      end
    end
    data::MOUNT["actors"].each{|a|raise "sprite no fallback #{a['key']}" unless [a["sprite"],a["fallback"]].compact.any?{|s|File.file?("Graphics/Characters/#{s}.png")}}
    raise "G6 milestone #{badge6}" unless BlueRegions.info("GALAR")["milestones"].include?(badge6)
    raise "G7/G8 milestones" unless %w[DARK DRAGON].all?{|x|BlueRegions.info("GALAR")["milestones"].include?(x)}
    @finale_portal=finale_portal;@shared_portal=shared_portal;@refresh_sprite=refresh_sprite
    @music=music || ->(rows,opts){default_battle_music(rows,opts)};@map_music=map_music || ->(id){default_map_music(id)};@preferred_format=preferred_format
    @host=MapIDGalarSixthEighthGyms::NativeHost.new(retry_target:->(kind){retry_target(kind)},validate_water:->(mid,tile){water?(mid,tile)},refresh:-> {refresh!},travel_check:->(target){passable_arrival?(target)},detector:detector||->(near,weather,variant){detector_message(near,weather,variant)},maze_clear:maze_clear||->(n){pbMessage("Labirinto #{n} concluido.")},preferred_format:preferred_format,music:@music,badge6:badge6,champion_milestone:champion_milestone)
    installed=[]
    begin
      data::MAPS.each do |id,r|
        GameData::MapMetadata.register(id:id,real_name:r.fetch("name"),outdoor_map:!r["interior"],announce_location:true,can_bicycle:!r["interior"],
          wild_battle_BGM:MapIDGalarMusic::WILD,trainer_battle_BGM:MapIDGalarMusic::TRAINER,wild_victory_BGM:MapIDGalarMusic::WILD_WIN,trainer_victory_BGM:MapIDGalarMusic::TRAINER_WIN)
        installed<<id
      end
      MapIDGalarSixthEighthGyms.prepare_rewards_explicit!
      MapIDGalarSixthEighthGyms.mount_explicit!(@host,data::SPEC,data::CATALOG,data::MOUNT)
      Object.prepend(Loader);Game_Map.prepend(Engine);Game_Player.prepend(PlayerMove)
      BlueMapIDRegionalPrologue.singleton_class.prepend(IndexFilter)
      BlueMusic.singleton_class.prepend(MapMusic) if defined?(BlueMusic)
      Scene_Map.prepend(DetectorScene) if defined?(Scene_Map)
      @ready=true
    rescue StandardError,ScriptError
      installed.each{|id|GameData::MapMetadata::DATA.delete(id)}
      raise
    end
    true
  end
  module Loader
    def load_data(path)
      key=path.is_a?(String) ? path.tr("\\","/").sub(%r{\A\./},"") : nil
      if MapIDGalarG6Native.context? && (m=key&.match(%r{\AData/Map(\d+)\.rxdata\z})) && MapIDGalarG6Native.map_owned?(m[1].to_i)
        return MapIDGalarG6Native.body(m[1].to_i)
      end
      val=super
      key=="Data/MapInfos.rxdata" ? MapIDGalarG6Native.add_infos(val) : val
    end
    private :load_data
  end
  def self.add_infos(idx)
    return idx unless context? && idx.is_a?(Hash) && data::MAPS.none?{|id,_|idx.key?(id)}
    idx.merge(@infos.transform_values{|b|Marshal.load(b)})
  end
  # Use ONLY installed/supplied Galar audio; missing new tracks documented in Audio report.
  MAP_FALLBACK={7008=>36,7009=>36,7010=>36,7017=>44,7018=>44,7019=>44,7147=>44,7148=>44,7020=>44,7128=>52,7129=>55,7130=>55,7131=>55,7132=>55,7133=>38,7134=>55,7135=>46,7136=>27,7137=>27}.freeze
  def self.default_map_music(id)
    n=MAP_FALLBACK[id];n ? MapIDGalarMusic.audio(MapIDGalarMusic.code(n)) : nil
  end
  def self.default_battle_music(rows,opts)
    return if MapIDGalarMusic.respond_to?(:muted?) && MapIDGalarMusic.muted?("trainer")
    row=rows.first;name=row["name"]
    track=case name
      when "Piers" then "SwSh 084 Battle! (Gym Leader Piers)"
      when "Marnie" then "SwSh 068 Battle! (Marnie)"
      when "Hop" then MapIDGalarMusic.code(8)
      when "Team Yell Grunt" then "SwSh 041 Battle! (Team Yell)"
      else opts[:venue]==:gym ? MapIDGalarMusic::GYM : MapIDGalarMusic::TRAINER
    end
    a=MapIDGalarMusic.audio(track)||MapIDGalarMusic.audio(MapIDGalarMusic::TRAINER)
    $PokemonGlobal.nextBattleBGM=a if a
  end
  def self.apply_map_audio(game_map)
    return unless context? && map_owned?(game_map.map_id)
    row=BlueMusic.entry("map",game_map.map_id) if defined?(BlueMusic)
    return if row && ["mute","custom"].include?(row[1])
    m=game_map.instance_variable_get(:@map);return unless m
    a=@map_music.call(game_map.map_id)
    m.autoplay_bgm=true;m.bgm=a || RPG::AudioFile.new("",100,100)
  end
  module MapMusic
    def apply_map(game_map)
      r=super;MapIDGalarG6Native.apply_map_audio(game_map);r
    end
  end
  module IndexFilter
    def exact_world?(idx)
      d=MapIDGalarG6Native.data
      if MapIDGalarG6Native.ready? && idx.is_a?(Hash) && d::MAPS.all?{|id,r|idx[id] && idx[id].name==r["name"]}
        return super(idx.reject{|id,_|d::MAPS.key?(id)})
      end
      super
    end
  end
  def self.borrow(id)
    return yield unless context? && map_owned?(id)
    rows=$data_tilesets;old=Thread.current[BANK]
    return yield if old && old[0].equal?(rows) && old[1]==id
    raise "G6 private role conflict" unless rows.is_a?(Array)&&rows[@role_ids[id]].nil?&&@roles[id]
    rows.singleton_class.prepend(RoleBank) unless rows.singleton_class.ancestors.include?(RoleBank)
    Thread.current[BANK]=[rows,id]
    begin;yield;ensure;Thread.current[BANK]=old;end
  end
  def self.role(rows,args)
    s=Thread.current[BANK];s && s[0].equal?(rows) && args==[@role_ids[s[1]]] ? @roles[s[1]] : nil
  end
  module RoleBank
    def [](*args);MapIDGalarG6Native.role(self,args)||super;end
  end
  module Engine
    def setup(id,*args,&block)
      r=MapIDGalarG6Native.borrow(id){super(id,*args,&block)}
      unless instance_variable_get(:@blue_lab_terrain_probe)
        MapIDGalarG6Native.inject(self,id)
        MapIDGalarG6Native.stop_water_vehicle! unless (7000...8000).include?(id)
      end
      r
    end
    def updateTileset(*args,&block);MapIDGalarG6Native.borrow(@map_id){super(*args,&block)};end
  end
  def self.inject(map,id)
    return unless context?
    portal_rows(id).each do |a|
      eid=a["eid"];e=map.events[eid]
      next if e && e.name=="Galar G6-8 portal #{eid}"
      raise "native gate conflict #{id}/#{eid}" unless MapIDGalarFirstGym.event(map,id,eid,a["cap"],"Galar G6-8 portal #{eid}","MapIDGalarG6Native.cross(self)",nil,1)
    end
    MapIDGalarSixthEighthGyms.inject(map,id)
  end
  def self.refresh!
    return unless context? && $game_map
    c=MapIDGalarSixthEighthGyms.instance_variable_get(:@campaign)
    return unless c
    before=$game_map.events.keys
    c.actors.each_value{|a|
      next unless a["map"]==$game_map.map_id
      e=$game_map.events[a["eid"]]
      if e && e.name=="Galar G6-8 #{a['key']}" && !c.actor_visible?(a["key"])
        e.erase if e.respond_to?(:erase)
      end
    }
    inject($game_map,$game_map.map_id)
    new_ids=$game_map.events.keys-before
    @refresh_sprite.call($game_map,new_ids) if @refresh_sprite && !new_ids.empty?
  end
  def self.guard?(guard)
    return true if guard.nil?
    s=MapIDGalarSixthEighthGyms.instance_variable_get(:@campaign)&.state
    case guard
    when "circhester_course_sword" then s && s[:variant]=="sword" && MapIDGalarSixthEighthGyms.gate?("register6")
    when "circhester_course_shield" then s && s[:variant]=="shield" && MapIDGalarSixthEighthGyms.gate?("register6")
    when "circhester_course_complete_sword" then s && s[:variant]=="sword" && MapIDGalarSixthEighthGyms.gate?("maze6_done")
    when "circhester_course_complete_shield" then s && s[:variant]=="shield" && MapIDGalarSixthEighthGyms.gate?("maze6_done")
    else MapIDGalarSixthEighthGyms.gate?(guard)
    end
  end
  def self.cross(i)
    return false unless context? && $game_map && $game_player && $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring && !@busy
    mid=$game_map.map_id;eid=i.instance_variable_get(:@event_id)
    a=portal_rows(mid).find{|r|r["eid"]==eid};return false unless a
    return false unless MapIDGalarFirstGym.contact(i,mid,eid,a["cap"],"Galar G6-8 portal #{eid}") && [$game_player.x,$game_player.y,$game_player.direction]==[*a["stand"],a["direction"]]
    # Only authenticated shared portal contact can invoke finale.
    if mid==7118 && @shared_portal
      result=@shared_portal.call(i,a)
      return result unless result.nil?
    end
    q=a["destinations"].find{|z|guard?(z["guard"])}
    unless q;pbMessage("A passagem ainda esta fechada.");return false;end
    target=q["target"]
    if mid==7020 && target[0]==7010 && @finale_portal
      ok=@finale_portal.call(i,a,target)
      return false unless ok && [$game_map.map_id,$game_player.x,$game_player.y]==target.first(3)
    else
      return false unless travel(target)
    end
    if mid==7020 && target[0]==7010
      return false unless MapIDGalarSixthEighthGyms.record_native_arrival
    end
    true
  end
  def self.retry_target(kind)
    return [7128,14,17,8] if kind==6
    return [7118,14,17,8] if kind==8
    if kind==7
      r=portal_rows(7009).find{|a|a["destinations"].any?{|d|d["target"][0]==7148}}
      return [7009,*r["stand"],10-r["direction"]] if r
    end
    nil
  end
  def self.passable_arrival?(target,water=false)
    id,x,y,dir=target
    if water
      return water?(id,[x,y]) && MapIDGalarSixthEighthGyms.water_mode?
    end
    probe=Game_Map.new;probe.instance_variable_set(:@blue_lab_terrain_probe,true);probe.setup(id)
    probe.valid?(x,y) && [2,4,6,8].any?{|d|probe.playerPassable?(x,y,d)}
  end
  def self.travel(target,water=false)
    return false if @busy || !passable_arrival?(target,water)
    @busy=true
    begin
      pbFadeOutIn{BlueRegionTravel.move_to(target)}
      ok=[$game_map.map_id,$game_player.x,$game_player.y]==target.first(3)
      update_vehicle if ok
      ok
    ensure
      @busy=false
    end
  end
  def self.water?(mid,xy)
    return false unless @water && @water[mid] && @water[mid][xy]
    if $game_map && $game_map.map_id==mid
      m=data::MASKS[mid]
      return false unless [$game_map.width,$game_map.height]==[m["w"],m["h"]]
      tag=$game_map.terrain_tag(*xy)
      return false unless tag && (tag.respond_to?(:id_number) ? tag.id_number : tag)==99
    end
    true
  end
  def self.walk?(mid,xy);!!(@mask && @mask[mid] && @mask[mid][xy]);end
  def self.hazard?(mid,xy);!!(@hazards && @hazards[mid] && @hazards[mid][xy]);end
  def self.free_event_cell?(xy)
    !$game_map.events.values.any?{|e|[e.x,e.y]==xy && !e.through && !(e.respond_to?(:erased?) && e.erased?)}
  end
  def self.blocked_forward?(mid,from,to)
    return false unless mid==7009
    a=data::BARRIER_DIST[from.join(",")];b=data::BARRIER_DIST[to.join(",")]
    return false unless a && b && b>a
    data::BARRIERS.any?{|r|a<=r["threshold"] && b>r["threshold"] && !MapIDGalarSixthEighthGyms.gate?(r["key"])}
  end
  def self.active_course?(mid)
    s=MapIDGalarSixthEighthGyms.instance_variable_get(:@campaign)&.state
    s && MapIDGalarSixthEighthGyms.gate?("register6") && data::SPEC["variant"][s[:variant]]["course"]==mid
  end
  def self.detector_message(near,storm,variant)
    # UI fallback is local rotating hint, no repeated dialog on every step.
    @detector_state=[near,storm,variant]
    return if @last_detector==near
    @last_detector=near
    # Non-modal local SE fallback; integrator may supply visual detector overlay.
    if near && near<=2 && File.file?("Audio/SE/GUI sel cursor.ogg")
      pbSEPlay("GUI sel cursor",70,near==1 ? 120 : 95)
    end
  end
  # Minimal non-modal native detector HUD, third-zone visibility adaptation.
  # No external art; original procedural UI, disposed when leaving course.
  def self.clear_detector_hud
    [@detector_sprite,@storm_sprite].compact.each do |s|
      s.bitmap.dispose if s.bitmap && !s.bitmap.disposed?
      s.dispose unless s.disposed?
    end
    @detector_sprite=@storm_sprite=nil;@hud_key=nil
  end
  def self.update_detector_hud
    unless context? && $game_map && active_course?($game_map.map_id) && $game_temp && !$game_temp.in_battle
      clear_detector_hud if @detector_sprite || @storm_sprite
      return
    end
    c=MapIDGalarSixthEighthGyms.instance_variable_get(:@campaign);s=c&.state
    if !s || s[:maze]>=3
      clear_detector_hud if @detector_sprite || @storm_sprite
      return
    end
    near,_,variant=(@detector_state || [nil,false,s[:variant]])
    storm=s[:maze]==2;key=[near,storm,variant,Graphics.width,Graphics.height]
    return if @hud_key==key
    clear_detector_hud
    @hud_key=key
    if storm
      @storm_sprite=Sprite.new;@storm_sprite.z=5000
      bm=Bitmap.new(Graphics.width,Graphics.height);@storm_sprite.bitmap=bm
      color=variant=="shield" ? Color.new(180,210,230,86) : Color.new(180,135,70,86)
      w=Graphics.width;h=Graphics.height;padx=w/4;pady=h/5
      bm.fill_rect(0,0,w,pady,color);bm.fill_rect(0,h-pady,w,pady,color)
      bm.fill_rect(0,pady,padx,h-2*pady,color);bm.fill_rect(w-padx,pady,padx,h-2*pady,color)
    end
    @detector_sprite=Sprite.new;@detector_sprite.z=5001;@detector_sprite.x=8;@detector_sprite.y=8
    bm=Bitmap.new(174,38);@detector_sprite.bitmap=bm
    bm.fill_rect(0,0,174,38,Color.new(18,27,40,190));bm.font.color=Color.new(255,255,255);bm.font.size=14
    bm.draw_text(6,0,162,21,"Detector de armadilhas",0)
    strength=near ? 4-near : 0
    3.times{|j|bm.fill_rect(7+j*49,24,43,8,j<strength ? Color.new(220,185,55) : Color.new(80,92,105))}
  end
  module DetectorScene
    def update(*args,&block)
      r=super;MapIDGalarG6Native.update_detector_hud;r
    end
    def main(*args,&block)
      super
    ensure
      MapIDGalarG6Native.clear_detector_hud
    end
  end
  def self.water_ride_active?
    $PokemonGlobal && ($PokemonGlobal.bicycle || @bike_water)
  end
  def self.stop_water_vehicle!
    return false unless @bike_water && $PokemonGlobal
    $PokemonGlobal.surfing=false;$PokemonGlobal.bicycle=!!@bike_prior
    @bike_water=false;@bike_prior=nil
    pbUpdateVehicle if respond_to?(:pbUpdateVehicle,true)
    true
  end
  def self.prepare_vehicle_move(player,d)
    off=DIRECTION[d];return unless off && $game_map && player.equal?($game_player)
    mid=$game_map.map_id;from=[player.x,player.y];to=[from[0]+off[0],from[1]+off[1]]
    if water?(mid,to) && water_ride_active? && MapIDGalarSixthEighthGyms.ride_water?(mid,to) && free_event_cell?(to)
      unless @bike_water;@bike_prior=$PokemonGlobal.bicycle;@bike_water=true;end
      $PokemonGlobal.bicycle=false;$PokemonGlobal.surfing=true
    elsif @bike_water && water?(mid,from) && walk?(mid,to) && free_event_cell?(to)
      # Native encounter selection may run inside move_generic, so present land state first.
      $PokemonGlobal.surfing=false
    end
  end
  def self.update_vehicle
    return unless $game_map && $game_player && $PokemonGlobal
    wet=context? && water?($game_map.map_id,[$game_player.x,$game_player.y]) && MapIDGalarSixthEighthGyms.water_mode?
    if wet && water_ride_active?
      unless @bike_water
        @bike_prior=$PokemonGlobal.bicycle
        @bike_water=true
      end
      $PokemonGlobal.bicycle=false;$PokemonGlobal.surfing=true
      pbUpdateVehicle if respond_to?(:pbUpdateVehicle,true)
    elsif @bike_water
      stop_water_vehicle!
    end
  end
  def self.try_seam(player,d)
    return nil unless context? && $game_map && player.equal?($game_player)
    s=data::SEAMS.find{|r|r["src"]==$game_map.map_id && r["cell"]==[player.x,player.y] && r["dir"]==d}
    return nil unless s
    if s["mode"]=="water"
      return false unless water_ride_active? && MapIDGalarSixthEighthGyms.water_mode?
    end
    travel(s["target"],s["mode"]=="water")
  end
  module PlayerMove
    def passable?(x,y,d,*args)
      if MapIDGalarG6Native.context? && equal?($game_player) && (off=DIRECTION[d]) && $game_map
        mid=$game_map.map_id;from=[x,y];to=[x+off[0],y+off[1]]
        return false if MapIDGalarG6Native.blocked_forward?(mid,from,to)
        if MapIDGalarG6Native.water?(mid,to)
          return MapIDGalarG6Native.water_ride_active? && MapIDGalarSixthEighthGyms.ride_water?(mid,to) && MapIDGalarG6Native.free_event_cell?(to)
        end
        if MapIDGalarG6Native.hazard?(mid,to) && MapIDGalarG6Native.active_course?(mid)
          return MapIDGalarG6Native.free_event_cell?(to)
        end
        if MapIDGalarG6Native.water?(mid,from) && MapIDGalarG6Native.walk?(mid,to)
          return MapIDGalarG6Native.water_ride_active? && MapIDGalarSixthEighthGyms.water_mode? && MapIDGalarG6Native.free_event_cell?(to)
        end
      end
      super
    end
    def move_generic(d,*args,&blk)
      if MapIDGalarG6Native.context? && equal?($game_player)
        seam=MapIDGalarG6Native.try_seam(self,d)
        return seam unless seam.nil?
        mid=$game_map.map_id;old=[x,y]
        MapIDGalarG6Native.prepare_vehicle_move(self,d)
        r=super
        if $game_map.map_id==mid && [x,y]!=old
          MapIDGalarG6Native.update_vehicle
          MapIDGalarSixthEighthGyms.step
        else
          MapIDGalarG6Native.update_vehicle
        end
        return r
      end
      super
    end
  end
end

