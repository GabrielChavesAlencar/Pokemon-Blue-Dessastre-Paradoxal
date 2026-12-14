# Scratch Windows phase bridge. The host supplies an already authenticated
# opening and read-only game-data adapters. No save IO or launch happens here.
module BlueGalarRoute2RailBridge
  ARMED=%w[GalarRoute2Story.rb GalarRoute2HopCheckpoint.rb GalarRoute2AfterBattle.rb
    GalarRoute2Session.rb GalarFirstRailJourney.rb].freeze
  RAIL=%w[GalarRailCohortWitness.rb GalarFirstRailPort.rb GalarStationLeonHost.rb
    GalarRailRuntimeBinding.rb GalarRailScratchBoot.rb].freeze
  DOCUMENTS=%w[Runtime/opening-manifest-with-rail.json Runtime/route2-signed-seats.json
    Runtime/rail-cohort-receipt.json Runtime/rail-world-audit.json Runtime/rail-stock-audit.json
    Runtime/station-leon-late-page-receipt.json].freeze

  def self.prepare(root:,read:,world:,world_pin:,activation:,activation_pin:,
                   engine_load:,decode:,isolated:,opening_ready:,world_live:)
    return nil if @started||![read,engine_load,decode,isolated,opening_ready,world_live].all?{|fn|fn.is_a?(Proc)}||
      isolated.call!=true||!root.is_a?(String)||File.symlink?(root)
    w=document(world,world_pin,65536)
    a=document(activation,activation_pin,8192)
    return nil unless w&&a&&w["files"].is_a?(Hash)&&w["rekey_route2_for_scratch"]==true&&
      w.values_at("r02_story_armed","native","mounted","installer","launcher_linked")==[false,false,false,false,false]&&
      a["world_sha256"]==world_pin&&a.values_at("armed","native","installer","requires_exact_game_loader")==[false,false,false,true]&&
      a["source_pins"].is_a?(Hash)&&a["source_pins"].keys.sort==(ARMED+["Campaign.route2-qa.rb"]).sort&&
      hex?(a["route2"])&&hex?(a["rail"])
    stock=->(path){read.call(:world,path)}
    docs=DOCUMENTS.to_h do |p|
      raw=stock.call(p)
      row=document(raw,w["files"][p],32768)
      return nil unless row
      [p,[raw.dup.freeze,row]]
    end
    opening,scene,cohort,audit,stock_audit,leon=DOCUMENTS.map{|p|docs.fetch(p)}
    return nil unless scene[1]["story_revision"]==a["route2"]&&cohort[1]["journey_digest"]==a["rail"]&&
      scene[1]["contacts"].is_a?(Hash)&&scene[1]["contacts"].keys.sort==%w[band hop_outdoors leon_tutorial magnolia_chat star]&&
      opening[1]["files"].is_a?(Hash)&&opening[1]["maps"].is_a?(Hash)&&
      scene[1]["contacts"].values.all?{|c|c.is_a?(Hash)&&[7012,7025].include?(c["map"])&&
        c["sha256"]==opening[1]["files"]["Data/Map#{c['map']}.rxdata"]}
    contacts=scene[1]["contacts"].to_h{|name,row|[name.to_sym,row.transform_keys(&:to_sym)]}
    scripts=(ARMED+RAIL).to_h do |name|
      armed=ARMED.include?(name)
      rel=armed ? name : "Runtime/#{name}"
      bytes=read.call(armed ? :activation : :world,rel)
      pin=armed ? a["source_pins"][name] : w["files"][rel]
      return nil unless pinned?(bytes,pin,100000)
      [name,bytes.dup.freeze]
    end.freeze
    verify=->(map,id,pin){@published==true&&isolated.call==true&&map&&map.map_id==id&&@witness.verify_live(map,pin)==true}
    arm=-> {
      next false if @started||isolated.call!=true||opening_ready.call!=true
      @started=true
      next false unless scripts.all?{|name,source|engine_load.call(name,source)==true}
      events=opening[1]["maps"].to_h{|id,rows|[Integer(id,10),rows]}
      @witness=BlueGalarOpeningAssetWitness.prepare(root:root,files:opening[1]["files"],events:events,decode:decode)
      next false unless @witness
      session=BlueGalarRoute2Session.prepare(revision:a["route2"],contacts:contacts,
        opening_chapter:-> {BlueGalarWedgehurstChapter.active},isolated:isolated,attest:verify)
      next false unless session
      rail=BlueGalarRailScratchBoot.prepare(cohort:cohort[0],cohort_pin:w["files"][DOCUMENTS[2]],
        world_audit:audit[0],world_audit_pin:w["files"][DOCUMENTS[3]],stock_audit:stock_audit[0],
        stock_audit_pin:w["files"][DOCUMENTS[4]],leon:leon[0],leon_pin:w["files"][DOCUMENTS[5]],
        opening_pin:w["files"][DOCUMENTS[0]],read:stock,decode:decode,isolated:isolated,world_live:world_live,
        opening_ready:-> {@published==true&&opening_ready.call==true},
        read_starter:session.method(:starter_receipt).to_proc,read_band:session.method(:band_receipt).to_proc)
      next false unless rail&&session.mount! == true&&rail.mount!(revision:a["rail"]) == true
      @mounted_session=session
      @published=true
    }
    -> {arm.call==true}
  rescue StandardError
    nil
  end

  def self.starter_receipt(meta);@mounted_session&.starter_receipt(meta) if @published==true;end
  def self.band_receipt(meta);@mounted_session&.band_receipt(meta) if @published==true;end

  def self.wild_ready?(meta,owner)
    @published==true&&owner.equal?($player)&&@mounted_session&.wild_ready?(meta)==true
  end

  def self.verify_wild_map?(map,id,pin)
    @published==true&&id==7012&&map&&map.equal?($game_map)&&map.map_id==id&&@witness.verify_live(map,pin)==true
  end

  def self.hex?(p);p.is_a?(String)&&p.match?(/\A[0-9a-f]{64}\z/);end
  def self.pinned?(b,p,limit)
    b.is_a?(String)&&b.bytesize.between?(1,limit)&&hex?(p)&&BlueGalarRailEngineEnvelope.sha256(b)==p
  end
  def self.document(b,p,limit)
    return nil unless pinned?(b,p,limit)
    value=BlueGalarRailEngineEnvelope.parse(b)
    value if value.is_a?(Hash)
  end
  private_class_method :hex?,:pinned?,:document
end
