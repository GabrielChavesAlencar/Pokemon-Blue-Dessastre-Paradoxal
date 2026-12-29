# Explicit encounter QA bridge; no auto-approval or native hooks on load.
# Signed source masks remain candidates. Proofs must be supplied by actual native QA.
module MapIDGalarEncounterBridge
  extend self
  D={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  NATIVE={Land:"hidden_land",Cave:"hidden_land",Water:"visible_water",OldRod:"fishing",GoodRod:"fishing",SuperRod:"fishing"}.freeze
  ACTORS=%w[visible_land visible_ground visible_flying visible_water berry_tree].freeze
  def data;MapIDGalarEncounterPendingData;end
  def pending_count;data::BINDINGS.size;end
  def canonical_aliases;data::ALIASES;end
  def approved_count;@approved ? @approved.size : 0;end
  def setup_map;(Thread.current[:mapid_galar_enc_setup]);end
  def with_setup_map(id);previous=setup_map;Thread.current[:mapid_galar_enc_setup]=id;begin;yield;ensure;Thread.current[:mapid_galar_enc_setup]=previous;end;end
  def region?
    $PokemonGlobal && $PokemonGlobal.blue_regions.is_a?(Hash) && $PokemonGlobal.blue_regions["current"]=="GALAR"
  end
  def validate_file(path,digest)
    return false unless path.is_a?(String) && digest.is_a?(String) && digest.match?(/\A[0-9a-f]{64}\z/) && File.file?(path) && !File.symlink?(path)
    BlueMapIDKalosStartSeal.crypto.sha256(File.binread(path))==digest
  end
  def digest_cells(cells)
    # Explicit subset proof format used by approval receipt; source mask digest
    # remains independently checked from signed source manifest.
    BlueMapIDKalosStartSeal.crypto.sha256(cells.sort.map{|xy|xy.join(",")}.join(";"))
  end
  def validate_mask_proof(mask,p,probe)
    raise "missing native approval #{mask['id']}" unless p.is_a?(Hash) && p["approved_after_native_qa"]==true && p["mask_id"]==mask["id"] && p["source_mask_sha256"]==mask["mask_sha256"]
    mid=mask["map_id"];expected=data::EXPECTED.fetch(mid)
    if mid==7147 && mask["method"]=="berry_tree" && mask["actor_tag"]=="tree-7147-92"
      raise "Bay VNext native guarded dry overlay not bound" unless defined?(MapIDGalarBayBeachNativeOverlay) && MapIDGalarBayBeachNativeOverlay.ready?
      raise "Bay berry stance mismatch" unless mask["cells"]==[MapIDGalarBayBeachData::STANCE]
    end
    raise "body SHA not in signed candidate source" unless expected["map_sha256"].include?(p["map_sha256"]) && validate_file(p["map_path"],p["map_sha256"])
    if !expected["role_sha256"].empty?
      raise "role SHA not in signed geometry" unless expected["role_sha256"].include?(p["role_sha256"])
    end
    raise "native role file proof required" unless validate_file(p["role_path"],p["role_sha256"])
    raise "native dimensions" unless p["dimensions"]==[mask["width"],mask["height"]]
    cells=p["approved_cells"]
    raise "empty/invalid subset" unless cells.is_a?(Array) && !cells.empty? && cells.uniq.size==cells.size && (cells-mask["cells"]).empty? && digest_cells(cells)==p["approved_mask_sha256"]
    # Native probe must check actual map, terrain/height, event obstruction and
    # method-specific semantics for every approved cell. Never auto-approve.
    raise "native terrain/actor proof failed" unless cells.all?{|xy|probe.call(mask,xy,p)==true}
    if mask["actor_tag"]
      raise "missing actual actor channel proof" unless p["actor_proof_sha256"].is_a?(String) && p["actor_proof_sha256"].match?(/\A[0-9a-f]{64}\z/)
    end
    raise "missing native QA log SHA" unless p["qa_log_sha256"].is_a?(String) && p["qa_log_sha256"].match?(/\A[0-9a-f]{64}\z/)
    cells
  end
  def bind_verified!(proofs:,native_probe:,weather_provider:,step_provider:,owned_map_methods:,water_pipeline:,actor_driver:nil)
    raise "already bound" if @installed
    raise "post-G5 integration required" unless MapIDGalarPostG5Bridge.bound?
    raise "invalid native callbacks" unless [native_probe,weather_provider,step_provider].all?{|p|p.respond_to?(:call)}
    raise "one water pipeline only" unless [:native_random,:visible_actor,:disabled].include?(water_pipeline)
    @weather=weather_provider;@step=step_provider;@water_pipeline=water_pipeline
    @ownership=owned_map_methods.map{|x|[Integer(x[0]),x[1].to_s]}.uniq
    @index=Hash.new{|h,k|h[k]=[]};@approved=[];@fishing={}
    validated={}
    data::BINDINGS.each do |b|
      m=data::MASKS.fetch(b["mask_id"]);p=proofs[m["id"]]
      next unless p # all unproved bindings remain inactive, never inferred
      method=m["method"]
      next if method=="visible_water" && water_pipeline==:disabled
      raise "tagged visible water requires actor pipeline" if method=="visible_water" && water_pipeline==:native_random && m["actor_tag"]
      if ACTORS.include?(method) && !(method=="visible_water" && water_pipeline==:native_random)
        raise "native actor driver required for #{method}" unless actor_driver && actor_driver.respond_to?(:approve_mask) && actor_driver.approve_mask(m,p)==true
      end
      cells=(validated[m["id"]] ||= validate_mask_proof(m,p,native_probe))
      row={"table_id"=>b["table_id"],"source_area_id"=>b["source_area_id"],"map_id"=>m["map_id"],"width"=>m["width"],"height"=>m["height"],
           "cells"=>cells,"map_sha256"=>p["map_sha256"],"mask_sha256"=>p["approved_mask_sha256"],"approved"=>true}
      row["actor_tag"]=m["actor_tag"] if m["actor_tag"]
      row["actor_proof_sha256"]=p["actor_proof_sha256"] if m["actor_tag"]
      if [7147,7148].include?(m["map_id"])
        row["source_map_id"]=7019;row["source_y_offset"]=m["map_id"]==7147 ? 37 : 62;row["split_manifest_sha256"]=data::SPLIT_SHA
      end
      row["required_gate"]=m["required_gate"] if m["required_gate"]
      @approved<<row
      Array(b["condition"]).each do |wet|
        cells.each do |xy|
          key=[m["map_id"],xy[0],xy[1],method,wet,m["actor_tag"]]
          @index[key]<<[b["source_area_id"],b["table_id"]]
        end
      end
      if method=="fishing"
        m["fishing_faces"].each{|dry,water|(@fishing[[m["map_id"],*dry]]||=[])<<water if cells.include?(dry)}
      end
    end
    raise "no native approved bindings" if @approved.empty?
    alias_ids=data::ALIASES.flat_map{|x|x.is_a?(Hash) ? [x["alias_table_id"]||x[:alias_table_id]].compact : []} if data::ALIASES.is_a?(Array)
    if alias_ids && @approved.any?{|r|alias_ids.include?(r["table_id"])};raise "canonical alias must not become a duplicate actor/table";end
    raise "one native context must have one actual source area" unless @index.values.all?{|vs|vs.map(&:first).uniq.size==1}
    # Managed map/type only when expressly approved by native QA. Old tables
    # remain untouched otherwise; do not suppress whole Galar merely because stage.
    @ownership.each do |mid,method|
      raise "ownership has no matching approved bindings #{mid}/#{method}" unless @index.keys.any?{|k|k[0]==mid && k[3]==method}
      raise "disabled water cannot claim native Water" if method=="visible_water" && water_pipeline==:disabled
    end
    MapIDGalarCompleteEncounters.bind!(@approved)
    MapIDGalarCompleteNativeAdapter.install!(
      context:method(:native_context),owned:method(:owned?),table_resolver:MapIDGalarCompleteEncounters.method(:resolve_table),
      step_provider:step_provider,scaler:-> {BlueCampaign.wild_level($player.party)})
    PokemonEncounters.prepend(SetupContext) unless PokemonEncounters.ancestors.include?(SetupContext)
    @installed=true
    true
  end
  def owned?(ctx,type)
    return false unless region?
    method=NATIVE[type];return false unless method
    mid=setup_map || ($game_map && $game_map.map_id)
    @ownership && @ownership.include?([mid,method])
  end
  def gate_receipts(mid,xy)
    bike=MapIDGalarSixthEighthGyms.water_mode?
    {water_bike:bike==true,weald_reopened:MapIDGalarPostG5Bridge.weald_reopened? == true,native_water_mode:bike==true && $PokemonGlobal.surfing==true && MapIDGalarSixthEighthGyms.ride_water?(mid,xy) == true}
  end
  def native_context(type)
    return nil unless region? && $game_map && $game_player && $player && !$player.party.empty?
    method=NATIVE[type];return nil unless method
    mid=$game_map.map_id;x=$game_player.x;y=$game_player.y
    weather=method=="fishing" ? "any" : @weather.call(mid)
    return nil unless weather.is_a?(String) || weather.is_a?(Symbol)
    weather=weather.to_s
    if method=="fishing"
      off=D[$game_player.direction];return nil unless off && Array(@fishing[[mid,x,y]]).include?([x+off[0],y+off[1]])
    elsif method=="visible_water"
      return nil unless @water_pipeline==:native_random && gate_receipts(mid,[x,y])[:native_water_mode]
    end
    rows=@index[[mid,x,y,method,weather,nil]]
    area=rows && rows.map(&:first).uniq
    return nil unless area && area.size==1
    {map:mid,area:area.first,x:x,y:y,width:$game_map.width,height:$game_map.height,region:"GALAR",weather:weather,gate_ok:true,gate_receipts:gate_receipts(mid,[x,y])}
  end
  module SetupContext
    def setup(id,*a,&b);MapIDGalarEncounterBridge.with_setup_map(id){super(id,*a,&b)};end
  end
end

