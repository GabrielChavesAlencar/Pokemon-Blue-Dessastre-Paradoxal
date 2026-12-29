# Production candidate; no QA imports, no auto-bind, no seed/transfer.
# Explicit activation only after both native selected receipts exported and trusted.
module MapIDGalarSelectedEncounterRuntime
  extend self
  ROOT="Data/blue-galar-post-g5"
  D={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  WEATHER={"none"=>"normal","normal"=>"normal","rain"=>"rain","storm"=>"thunderstorm","thunderstorm"=>"thunderstorm",
    "sun"=>"intense_sun","intensesun"=>"intense_sun","snow"=>"snow","blizzard"=>"snowstorm","sandstorm"=>"sandstorm",
    "fog"=>"fog","heavyfog"=>"fog","overcast"=>"overcast"}.freeze
  def digest(p);BlueMapIDKalosStartSeal.crypto.sha256(File.binread(p));end
  def pin?(p,h);MapIDGalarEncounterBridge.validate_file(p,h);end
  def fail!(msg);raise "Galar encounter release #{msg}";end
  def group_method(t)
    return "hidden_land" if t==:Land # grass only; do not claim Cave/time-specific Land
    return "fishing" if [:OldRod,:GoodRod,:SuperRod].include?(t)
    nil
  end
  def bound?;@bound==true;end
  def bind!(release_data_sha256:,pending_data_sha256:,native_adapter_sha256:)
    fail!("already bound") if @bound || MapIDGalarEncounterBridge.approved_count>0
    fail!("post-G5 not ready") unless MapIDGalarPostG5Bridge.bound?
    fail!("release data pin") unless pin?("#{ROOT}/SelectedEncounterReleaseData.rb",release_data_sha256)
    fail!("pending pin") unless pin?("#{ROOT}/EncounterPendingData.rb",pending_data_sha256)
    fail!("native adapter pin") unless pin?("Data/blue-galar-complete-encounters/MapIDGalarCompleteNativeAdapter-CANDIDATE.rb",native_adapter_sha256) && MapIDGalarCompleteNativeAdapter.respond_to?(:native_form_matches?)
    load "#{ROOT}/SelectedEncounterReleaseData.rb"
    data=MapIDGalarSelectedEncounterReleaseData
    fail!("pending scope") unless data::PENDING_SHA==pending_data_sha256 && data::NATIVE_ADAPTER_SHA==native_adapter_sha256 && data::GROUPS.length==39 && data::PROOFS.length==39
    fail!("receipt scope") unless data::QA_RECEIPTS.keys.sort==%w[shield sword] && data::BINDINGS==350
    @groups=data::GROUPS
    @proofs=data::PROOFS
    @pins={};@verified={};@raw={}
    @proofs.each do |id,p|
      mask=MapIDGalarEncounterPendingData::MASKS.fetch(id)
      mid=mask["map_id"];method=mask["method"]
      fail!("wrong group #{id}") unless @groups.include?([mid,method]) && %w[hidden_land fishing].include?(method)
      fail!("source files #{id}") unless pin?(p["map_path"],p["map_sha256"]) && pin?(p["role_path"],p["role_sha256"])
      if p["terrain_module_path"]
        fail!("terrain module pin #{id}") unless pin?(p["terrain_module_path"],p["terrain_module_sha256"])
      end
      if @pins[mid]
        fail!("conflicting body/role for #{mid}") unless %w[map_sha256 role_sha256].all?{|k|@pins[mid][k]==p[k]}
      else
        @pins[mid]=p
      end
    end
    count=MapIDGalarEncounterPendingData::BINDINGS.count{|b|@proofs.key?(b["mask_id"])}
    fail!("binding count") unless count==350
    # Native QA already attested every exact cell. Bridge validates source, paths,
    # subset hash and this sealed proof equality. Actual effective role/body is
    # checked lazily per live map object before ownership, every context checks terrain.
    MapIDGalarEncounterBridge.singleton_class.prepend(LiveScope)
    MapIDGalarEncounterBridge.bind_verified!(proofs:@proofs,native_probe:method(:sealed_cell?),weather_provider:method(:actual_weather),
     step_provider:method(:step),owned_map_methods:@groups,water_pipeline: :disabled)
    fail!("unexpected runtime binding count") unless MapIDGalarEncounterBridge.approved_count==350
    @bound=true
    # If binding after a live map load, explicitly refresh only encounters for
    # that current verified map; never alter a save or transfer player.
    if $game_map && @pins[$game_map.map_id] && $PokemonEncounters && verify_live?($game_map)
      $PokemonEncounters.setup($game_map.map_id)
    end
    true
  end
  def sealed_cell?(mask,xy,p)
    expected=@proofs[mask["id"]]
    expected && expected==p && expected["approved_cells"].include?(xy) &&
      expected["approved_after_native_qa"]==true
  end
  def actual_weather(mid)
    return nil unless $game_map && $game_map.map_id==mid && $game_screen
    raw=$game_screen.weather_type;raw=raw.id if raw.respond_to?(:id)
    return "normal" if raw==0
    return nil if raw.nil? # unknown never defaults to normal
    WEATHER[raw.to_s.downcase.gsub(/[^a-z]/,"")]
  end
  def step(type,map)
    return 0 if group_method(type)=="fishing"
    version=$PokemonGlobal.respond_to?(:encounter_version) ? $PokemonGlobal.encounter_version : 0
    local=GameData::Encounter.get(map,version||0);rate=local&&local.step_chances[type]
    return rate if rate.is_a?(Numeric)&&rate>0
    prior=GameData::Encounter.get(7016,0);rate=prior&&prior.step_chances[:Land]
    fail!("missing verified Galar rate") unless rate.is_a?(Numeric)&&rate>0
    rate
  end
  def same_table?(a,b,dims)
    return false unless a&&b
    if dims.length==1
      return false unless a.xsize==dims[0]&&b.xsize==dims[0]
      return (0...dims[0]).all?{|i|a[i]==b[i]}
    end
    w,h,z=dims
    return false unless [a.xsize,a.ysize,a.zsize]==dims&&[b.xsize,b.ysize,b.zsize]==dims
    (0...z).all?{|k|(0...h).all?{|y|(0...w).all?{|x|a[x,y,k]==b[x,y,k]}}}
  end
  def verify_live?(m)
    return false unless m&&@pins
    p=@pins[m.map_id];return false unless p
    actual=m.instance_variable_get(:@map);return false unless actual
    key=[m.object_id,actual.object_id,MapIDGalarSixthEighthGyms.water_mode? == true]
    return @verified[m.map_id][1] if @verified[m.map_id]&&@verified[m.map_id][0]==key
    ok=false
    begin
      raw,role=@raw[m.map_id]||= [Marshal.load(File.binread(p["map_path"])),Marshal.load(File.binread(p["role_path"]))]
      idx=p["role_index"]=="body_tileset_id" ? raw.tileset_id : (p["role_index"]||1)
      t=role[idx]
      ok=raw.is_a?(RPG::Map)&&t.is_a?(RPG::Tileset)&&[m.width,m.height]==[raw.width,raw.height]&&
        same_table?(actual.data,raw.data,[raw.width,raw.height,3])&&m.instance_variable_get(:@tileset_name)==t.tileset_name&&
        %i[passages priorities terrain_tags].all?{|k|src=t.public_send(k);live=m.instance_variable_get(:"@#{k}");src&&live&&same_table?(live,src,[src.xsize])}
    rescue StandardError
      ok=false
    end
    @verified[m.map_id]=[key,ok]
    ok
  end
  def owned_live?(type)
    method=group_method(type);return false unless method&&@groups&&MapIDGalarEncounterBridge.region?
    version=$PokemonGlobal.respond_to?(:encounter_version) ? $PokemonGlobal.encounter_version : 0
    return false unless (version||0)==0 # only original QA encounter version attested
    mid=MapIDGalarEncounterBridge.setup_map||($game_map&&$game_map.map_id)
    return false unless $game_map&&$game_map.map_id==mid&&@groups.include?([mid,method])
    verify_live?($game_map)
  end
  def event_free?(m,xy)
    !m.events.values.any?{|e|[e.x,e.y]==xy&&!e.instance_variable_get(:@erased)}
  end
  def fishable?(m,xy)
    return false unless m.valid?(*xy)
    t=m.terrain_tag(*xy)
    t.respond_to?(:can_fish) ? t.can_fish==true : (t.respond_to?(:can_fish?)&&t.can_fish? == true)
  end
  def tag_number(t);t.respond_to?(:id_number) ? t.id_number : t;end
  def dry?(m,xy)
    m.valid?(*xy)&&event_free?(m,xy)&&!fishable?(m,xy)&&tag_number(m.terrain_tag(*xy))!=99
  end
  def live_context?(type,ctx)
    return false unless ctx&&owned_live?(type)&&$PokemonGlobal.surfing!=true
    m=$game_map;xy=[ctx[:x],ctx[:y]]
    return false unless dry?(m,xy)
    if group_method(type)=="hidden_land"
      return tag_number(m.terrain_tag(*xy))==10
    end
    off=D[$game_player.direction];return false unless off
    water=[xy[0]+off[0],xy[1]+off[1]]
    fishable?(m,water)&&event_free?(m,water)
  end
  module LiveScope
    def owned?(ctx,type);MapIDGalarSelectedEncounterRuntime.owned_live?(type)&&super;end
    def native_context(type)
      return nil unless MapIDGalarSelectedEncounterRuntime.owned_live?(type)
      ctx=super
      MapIDGalarSelectedEncounterRuntime.live_context?(type,ctx) ? ctx : nil
    end
  end
end


