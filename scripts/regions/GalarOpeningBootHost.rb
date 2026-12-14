# Entry for a disposable Windows boot, not a production or save installer.
require "digest"
require "json"
module BlueGalarOpeningBootHost
  PRELOAD=%w[GalarOpeningLifecycleV2.rb GalarOpeningAssetWitness.rb GalarApprovedOpening.rb
    GalarFirstHopBattle.rb GalarWealdDoor.rb GalarWealdBattleRuntime.rb GalarWealdNativeRecovery.rb
    GalarWealdChapter.rb GalarWealdOpeningPortV2.rb GalarWedgehurstChapter.rb GalarWedgehurstPreviewBinding.rb
    GalarSoniaDexSaveGuard.rb GalarRoute1CohortSeal.rb GalarRoute1CandidateBoot.rb].map(&:freeze).freeze
  ROUTE=%w[GalarRoute1EncounterSource.rb GalarRoute1FieldSheetBinding.rb GalarRoute1SpriteHost.rb
    GalarRoute1VisibleActors.rb GalarRoute1VisiblePopulation.rb GalarRoute1VisibleBattle.rb
    GalarRoute1VisibleRuntime.rb GalarRoute1EncounterNativeBinding.rb GalarRoute1InstallBoundary.rb
    GalarRoute01NativePages.rb GalarRoute01Pickups.rb GalarRoute01PostWealdSourceGate.rb].map(&:freeze).freeze
  SCRIPT_NAMES=(PRELOAD+ROUTE+%w[GalarOpeningBootHost.rb Journey.rb]).sort.map(&:freeze).freeze

  # The Windows candidate runner supplies the two review pins and the local
  # engine adapters. No library resolution, downloaded code or save IO here.
  def self.boot!(root:,manifest:,manifest_pin:,receipt:,receipt_pin:,isolated:,engine_load:,
                 decode_asset:,live_dex:,journey_ready:,appearance:,link_region:,rng:)
    return false if @attempted||!root.is_a?(String)||File.symlink?(root)||
      ![isolated,engine_load,decode_asset,live_dex,journey_ready,appearance,link_region].all?{|f|f.is_a?(Proc)}||
      isolated.call!=true||journey_ready.call!=true||!rng.respond_to?(:rand)||
      !pinned?(manifest,manifest_pin,32768)||!pinned?(receipt,receipt_pin,32768)
    proof=JSON.parse(receipt)
    cfg=JSON.parse(manifest)
    return false unless proof.is_a?(Hash)&&cfg.is_a?(Hash)&&cfg["files"].is_a?(Hash)&&cfg["maps"].is_a?(Hash)&&
      proof["maps"]==cfg["maps"].keys.map{|id|Integer(id,10)}.sort&&proof["maps"].size==9&&
      proof["manifest_candidate_sha256"]==manifest_pin&&
      %w[lifecycle_callback_loaded natural_producers_loaded new_game_enabled native installer].all?{|k|proof[k].equal?(false)}&&
      proof["route1_script_count"]==12&&proof["route1_page_count"]==5&&
      proof["runtime_scripts"].is_a?(Hash)&&proof["runtime_scripts"].keys.sort==SCRIPT_NAMES
    base=File.realpath(root)
    return false unless File.directory?(base)
    byte_pins=proof["runtime_scripts"].transform_keys{|name|"Runtime/"+name}
    byte_pins["Runtime/wedgehurst_manifest.json"]=proof["wedgehurst_data_sha256"]
    byte_pins["Runtime/opening_route1_boot_candidate.json"]=proof["route1_boot_candidate_sha256"]
    byte_pins["Runtime/route1_generated_pages_receipt.json"]=proof["route1_generated_pages_sha256"]
    scripts=byte_pins.to_h do |path,pin|
      content=read(base,path,100_000)
      return false unless pinned?(content,pin,100_000)
      [path,content.freeze]
    end.freeze
    route_manifest=scripts.fetch("Runtime/opening_route1_boot_candidate.json")
    route=JSON.parse(route_manifest)
    return false unless route["candidate_load_order"]==ROUTE &&
      route["scripts"]==ROUTE.to_h{|name|[name,proof["runtime_scripts"][name]]}
    wedgehurst=scripts.fetch("Runtime/wedgehurst_manifest.json")
    @attempted=true
    return false unless PRELOAD.all?{|name|engine_load.call(name,scripts.fetch("Runtime/"+name))==true}
    digest=->(raw){Digest::SHA256.hexdigest(raw)}
    witness=nil
    linked=false
    native_ready=-> { linked==true&&isolated.call==true&&journey_ready.call==true }
    verify_weald=->(map,_plane,pin){witness.verify_live(map,pin)}
    verify_map=->(src,role,id,pin){witness.verify_role(src,role,id,pin)}
    verify_dex=->(region,slot,pin){witness.verify_dex(region,slot,pin,live_dex.call)}
    product=BlueGalarOpeningLifecycleV2.boot!(root:base,manifest:manifest,pin:manifest_pin,digest:digest,
      role_probe:->(dir,schema,events) {
        witness=BlueGalarOpeningAssetWitness.prepare(root:dir,files:schema.fetch("files"),events:events,decode:decode_asset)
        !witness.nil?
      },
      mount_weald:->(_dir,schema,ready) {
        BlueGalarWealdOpeningPortV2.bind!(manifest:schema,outer_ready:ready,
          verified_load:witness.method(:verified_load).to_proc,verify_live:verify_weald,appearance_role:appearance)==true
      },
      mount_wedgehurst:->(_dir,schema,ready) {
        mount=BlueGalarRoute1CandidateBoot.prepare(manifest:route_manifest,
          pin:proof["route1_boot_candidate_sha256"],opening_files:schema.fetch("files"),digest:digest,
          read:->(path){scripts[path]||read_outer(base,path,schema.fetch("files"))},
          outer_ready:ready,load_verified:->(name,bytes){
            sealed=scripts["Runtime/"+name]
            ROUTE.include?(name)&&sealed==bytes&&engine_load.call(name,sealed)==true
          },
          resolve_disk_role:witness.method(:resolve_route_role).to_proc,
          verify_live:witness.method(:verify_live).to_proc,rng:rng)
        next false unless mount&&BlueGalarWedgehurstPreviewBinding.attach!(payload:wedgehurst,
          pin:proof["wedgehurst_data_sha256"],verify_blob:->(raw,pin){pinned?(raw,pin,32768)},
          verify_map:verify_map,verify_dex:verify_dex,
          owner_weald:BlueGalarWealdOpeningPortV2.method(:after_mom).to_proc,start_encounters:mount,
          outer_ready:ready)==true
        linked=link_region.call(BlueGalarOpeningLifecycleV2::RegionStartBridge)==true
      },runtime_ready:native_ready)
    product==true
  rescue StandardError
    false
  end

  def self.read_outer(base,path,pins)
    return nil unless pins[path]&&(path=="Data/Map7011.rxdata"||path=="Data/encounters.dat"||
      path.match?(/\AGraphics\/Characters\/Followers\/(SKWOVET|ROOKIDEE|WOOLOO|NICKIT)\.png\z/))
    read(base,path,16*1024*1024)
  end

  def self.read(base,relative,limit)
    p=base
    return nil unless relative.split("/").all?{|name|p=File.join(p,name);!File.symlink?(p)}
    return nil unless File.file?(p)&&File.realpath(p).start_with?(base+File::SEPARATOR)
    size=File.size(p)
    return nil unless size.between?(1,limit)
    bytes=File.binread(p,size+1)
    bytes if bytes.bytesize==size
  end

  def self.pinned?(bytes,pin,limit)
    bytes.is_a?(String)&&bytes.bytesize.between?(1,limit)&&pin.is_a?(String)&&
      pin.match?(/\A[a-f0-9]{64}\z/)&&Digest::SHA256.hexdigest(bytes)==pin
  end
  private_class_method :pinned?,:read,:read_outer
end
