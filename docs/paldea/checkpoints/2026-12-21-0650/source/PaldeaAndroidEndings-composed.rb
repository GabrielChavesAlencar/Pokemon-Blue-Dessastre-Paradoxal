# Verified additions to the native Mesagoza/Academy map readers only.
module PaldeaAndroidEndings
  ROOT="Data/blue-paldea-endings-android/".freeze
  VALID={8002=>[15,16,19,20,21].freeze,8031=>[15].freeze}.freeze
  CAT={"league"=>[8002].freeze,"star"=>[8002,8031].freeze}.freeze

  def self.prepare!(plan, plan_sha:, crypto:, json:, approved_copy:, authorized_paths:)
    return false unless approved_copy.equal?(true) && !@map_rows &&
      crypto.respond_to?(:sha256) && json.respond_to?(:parse) &&
      authorized_paths.respond_to?(:call) &&
      crypto.sha256(plan)==plan_sha &&
      BluePocoPaldeaNative.active?(8002) && BluePocoPaldeaNative.active?(8031)
    cfg=json.parse(plan)
    return false unless cfg["status"]=="OFFLINE_SMALL_OVERLAY_NO_ACTIVATION"
    cats=CAT.keys.select{|key| authorized_paths.call(key)==true}
    return false if cats.empty?
    expected_ready = cats.include?("league") && defined?(PaldeaVictoryRoad) &&
                     defined?(PaldeaAndroidPrivateCampaign) && PaldeaIntegrated.approved?(8033)
    return false if cats.include?("league") && !expected_ready
    if cats.include?("star")
      return false unless defined?(PaldeaStarfall) && defined?(PaldeaAndroidPrivateCampaign) &&
        [8059,8060,8061,8062].all?{|id| PaldeaIntegrated.approved?(id)} &&
        BluePocoPaldeaNative.active?(8058)
    end
    cfg.fetch("base_android_maps").each do |mid,digest|
      native=File.join("Data/blue-paldea-opening","Map#{Integer(mid)}.rxdata")
      return false unless File.file?(native) && !File.symlink?(native) && crypto.sha256(File.binread(native))==digest
    end
    map_rows={}
    loaded={}
    cfg.fetch("events").each do |r|
      cat,id,eid=r.values_at("category","map","event")
      next unless cats.include?(cat)
      return false unless CAT.fetch(cat).include?(id) && VALID.fetch(id).include?(eid) && !loaded[[id,eid]]
      fname=ROOT+"Event#{id}-#{eid}.rxdata"
      return false unless r.fetch("asset")==fname && File.file?(fname) && !File.symlink?(fname) &&
        File.size(fname)<=32_000 && crypto.sha256(File.binread(fname))==r.fetch("sha256")
      event=load_data(fname)
      return false unless event.is_a?(RPG::Event) && event.id==eid && event.name==r.fetch("label") &&
        [event.x,event.y]==r.fetch("at") && event.pages.length==1
      (map_rows[id]||={})[eid]=event
      loaded[[id,eid]]=true
    end
    req=[]
    req.concat([[8002,15],[8002,16]]) if cats.include?("league")
    req.concat([[8002,19],[8002,20],[8002,21],[8031,15]]) if cats.include?("star")
    return false unless loaded.keys.sort==req.sort
    cells=cfg.fetch("league_corridor").fetch("floor_384_to_385")
    return false unless cells.length==75 && cells.uniq==cells && cells.include?([12,1]) &&
      cells.all?{|x,y| x.is_a?(Integer) && x.between?(0,99) && y.is_a?(Integer) && y.between?(0,88)}
    @issued={
      league_cells:cats.include?("league") ? cells.map(&:freeze).freeze : [].freeze,
      map_rows:map_rows.transform_values(&:freeze).freeze
    }.freeze
  rescue StandardError, ScriptError
    false
  end

  def self.install!(ticket:,ready:,approved_copy:)
    return false unless approved_copy.equal?(true) && !@map_rows &&
      @issued && @issued.equal?(ticket) && ready.respond_to?(:call) &&
      defined?(BluePocoPaldeaNative)
    @league_cells=ticket[:league_cells]
    @map_rows=ticket[:map_rows]
    @ready=ready
    @issued=nil
    owner=BluePocoPaldeaNative.singleton_class
    owner.prepend(Native) unless owner.ancestors.include?(Native)
    true
  rescue StandardError, ScriptError
    false
  end

  def self.overlay!(map,id)
    return map unless @ready && @ready.call.equal?(true)
    rows=@map_rows[id]
    return map unless rows
    rows.each do |eid,event|
      raise "Paldea ending event ID conflict" if map.events.key?(eid)
      raise "Paldea ending reserved tile conflict" if map.events.values.any?{|src| [src.x,src.y]==[event.x,event.y]}
    end
    if id==8002
      table=map.data
      @league_cells.each do |x,y|
        raise "Paldea League corridor collided with another patch" unless
          [384,385].include?(table[x,y,0]) && table[x,y,1]==0 && table[x,y,2]==0
      end
      @league_cells.each{|x,y| table[x,y,0]=385}
    end
    # Each load receives a fresh event object. Never share mutable RPG::Event
    # instances with another map, profile, or older loaded Game_Map.
    rows.each{|eid,event| map.events[eid]=Marshal.load(Marshal.dump(event))}
    map
  end

  module Native
    def read_owned_map(id,&reader)
      PaldeaAndroidEndings.overlay!(super,id)
    end
  end
end
