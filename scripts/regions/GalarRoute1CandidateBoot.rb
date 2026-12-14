# Candidate-only adapter for the verified Windows opening boot host.
# Loading this module does not load gameplay sources or register hooks.
module BlueGalarRoute1CandidateBoot
  def self.prepare(manifest:,pin:,opening_files:,digest:,read:,outer_ready:,load_verified:,
                   resolve_disk_role:,verify_live:,rng:)
    return nil unless [outer_ready,load_verified,resolve_disk_role,verify_live].all?{|f|f.is_a?(Proc)} &&
      rng.respond_to?(:rand)
    seal=BlueGalarRoute1CohortSeal.prepare(manifest:manifest,pin:pin,opening_files:opening_files,
      digest:digest,read:read)
    return nil unless seal
    revision=seal.fetch(:map_sha256)
    body=read.call("Data/Map7011.rxdata")
    return nil unless body.is_a?(String)&&body.bytesize.between?(1,16*1024*1024)&&digest.call(body)==revision
    raw_role=resolve_disk_role.call(body.dup.freeze,revision)
    return nil unless raw_role.is_a?(Array)&&raw_role.length==2
    raw,role=raw_role
    return nil unless defined?(RPG::Map)&&raw.is_a?(RPG::Map)&&[raw.width,raw.height]==[30,26]&&
      raw.events.keys.sort==seal.fetch(:event_ids)&&role&&role.id==raw.tileset_id&&
      role.tileset_name=="QA_Galar_Peer_7011"
    started=false
    mounted=false
    # Pass this closure as WedgehurstPreviewBinding's start_encounters.
    # armed is initially false until the Wedgehurst contract is published.
    proc do |chapter,map_row,armed|
      begin
        next false if started || outer_ready.call!=false ||
          !armed.is_a?(Proc)||armed.call!=false||!chapter||!chapter.respond_to?(:route1_wild_ready?)||
          !map_row.is_a?(Hash)||map_row.values_at(:id,:sha256,:size)!=[7011,revision,[30,26]]
        started=true
        scope_ready=-> { mounted==true&&outer_ready.call==true&&armed.call==true }
        loaded=seal.fetch(:runtime_order).all?{|name|
          load_verified.call(name,seal.fetch(:verified_scripts).fetch(name))==true
        }
        next false unless loaded
        pages=BlueGalarRoute01NativePages
        next false unless pages.bound? == false
        verify_disk=->(candidate,tileset,sha){candidate.equal?(raw)&&tileset.equal?(role)&&sha==revision}
        pages.adopt_compiled!(raw,role,revision:revision,
          binding_sha256:seal.fetch(:pickup_binding_sha256),verify_disk:verify_disk,digest:digest,
          scope_ready:scope_ready)
        next false unless pages.bound? == true
        sheet=BlueGalarRoute1FieldSheetBinding.bind(hashes:seal.fetch(:sheet_hashes))
        next false unless sheet.is_a?(Proc)
        live=->(map,sha){sha==revision&&verify_live.call(map,sha)==true&&pages.authentic_runtime?(map)==true}
        mounted=BlueGalarRoute1InstallBoundary.activate!(map_pin:revision,art_pin:seal.fetch(:art_pin),
          grass:seal.fetch(:grass),attest_map:live,sheet_for:sheet,rng:rng,chapter:chapter,
          scope_ready:scope_ready)==true
      rescue StandardError
        false
      end
    end
  rescue StandardError
    nil
  end
end
