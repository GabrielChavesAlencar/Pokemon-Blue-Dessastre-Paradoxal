# Candidate-only Route 1 preflight. No code loading or hook registration here.
require "json"
module BlueGalarRoute1CohortSeal
  SCHEMA="blue-galar-route1-window-source-cohort-v2".freeze
  ORDER=%w[GalarRoute1EncounterSource.rb GalarRoute1FieldSheetBinding.rb GalarRoute1SpriteHost.rb
    GalarRoute1VisibleActors.rb GalarRoute1VisiblePopulation.rb GalarRoute1VisibleBattle.rb
    GalarRoute1VisibleRuntime.rb GalarRoute1EncounterNativeBinding.rb GalarRoute1InstallBoundary.rb
    GalarRoute01NativePages.rb GalarRoute01Pickups.rb GalarRoute01PostWealdSourceGate.rb].map(&:freeze).freeze
  SPECIES=%w[SKWOVET ROOKIDEE WOOLOO NICKIT].map(&:freeze).freeze
  APPROVED_ART_SHA256="6b1aea56d138cc79dc30d2e4f5e50639ca12bc5fa1f247a45eac01e4c0144e07".freeze
  EVENTS=[7261,7262,7263,7264,7265].freeze
  KEYS=%w[schema map_id map_sha256 encounter_data_sha256 event_ids grass generated_binding_sha256
    generated_receipt_sha256 scripts candidate_load_order executable_activation native].sort.freeze

  def self.prepare(manifest:, pin:, opening_files:, digest:, read:)
    return nil unless digest.is_a?(Proc) && read.is_a?(Proc) && opening_files.is_a?(Hash) &&
      hex?(pin) && manifest.is_a?(String) && manifest.bytesize.between?(1,32768) && digest.call(manifest)==pin
    row=JSON.parse(manifest)
    return nil unless row.is_a?(Hash) && row.keys.sort==KEYS && row["schema"]==SCHEMA &&
      row["map_id"]==7011 && row["event_ids"]==EVENTS && row["candidate_load_order"]==ORDER &&
      row["executable_activation"].equal?(false) && row["native"].equal?(false) &&
      row["scripts"].is_a?(Hash) && row["scripts"].keys.sort==ORDER.sort &&
      row["scripts"].values.all?{|h|hex?(h)} &&
      %w[map_sha256 encounter_data_sha256 generated_binding_sha256 generated_receipt_sha256].all?{|k|hex?(row[k])}
    data={"Data/Map7011.rxdata"=>row["map_sha256"],"Data/encounters.dat"=>row["encounter_data_sha256"]}
    return nil unless data.all?{|name,sha|opening_files[name]==sha&&check(read,digest,name,sha,16*1024*1024)}
    grass=row["grass"]
    return nil unless signed_grass?(grass)
    sheets=SPECIES.to_h do |species|
      name="Graphics/Characters/Followers/#{species}.png"
      sha=opening_files[name]
      return nil unless hex?(sha)&&check(read,digest,name,sha,16*1024*1024)
      [species.to_sym,sha.dup.freeze]
    end
    scripts=ORDER.to_h do |name|
      body=check(read,digest,"Runtime/"+name,row["scripts"][name],100_000)
      return nil unless body
      [name,body.dup.freeze]
    end
    receipt_bytes=check(read,digest,"Runtime/route1_generated_pages_receipt.json",
      row["generated_receipt_sha256"],8192)
    return nil unless receipt_bytes
    mirror=JSON.parse(receipt_bytes)
    names=ORDER.last(3)
    return nil unless mirror.is_a?(Hash) &&
      mirror.keys.sort==%w[binding_sha256 event_ids files installer lifecycle_gate_required map map_sha256 mirrors_only_changed_flags native] &&
      mirror["map"]==7011 && mirror["map_sha256"]==row["map_sha256"] &&
      mirror["binding_sha256"]==row["generated_binding_sha256"] && mirror["event_ids"]==EVENTS &&
      mirror["files"]==names.to_h{|name|[name,row["scripts"].fetch(name)]} &&
      mirror["mirrors_only_changed_flags"].equal?(true) && mirror["lifecycle_gate_required"].equal?(true) &&
      mirror["native"].equal?(false) && mirror["installer"].equal?(false)
    pickup=scripts.fetch("GalarRoute01Pickups.rb")
    revision='REVISION_PINS = {"'+row["map_sha256"]+'"=>"'+row["generated_binding_sha256"]+'"}.freeze'
    return nil unless pickup.scan(revision).size==1
    {map_id:7011,map_sha256:row["map_sha256"].dup.freeze,
     stock_encounter_sha256:row["encounter_data_sha256"].dup.freeze,event_ids:EVENTS,
     art_pin:APPROVED_ART_SHA256,grass:grass.map(&:freeze).freeze,sheet_hashes:sheets.freeze,
     pickup_binding_sha256:mirror["binding_sha256"].dup.freeze,
     runtime_order:ORDER,verified_scripts:scripts.freeze,native:false}.freeze
  rescue StandardError
    nil
  end

  def self.signed_grass?(grass)
    return false unless grass.is_a?(Array)&&grass.size==42&&grass.uniq.size==42&&
      grass.all?{|p|p.is_a?(Array)&&p.size==2&&p[0].is_a?(Integer)&&p[0].between?(0,29)&&
        p[1].is_a?(Integer)&&p[1].between?(0,25)}
    cells=grass.to_h{|p|[p,true]}
    sizes=[]
    until cells.empty?
      start=cells.keys.first
      cells.delete(start)
      queue=[start]
      queue.each do |x,y|
        [[x+1,y],[x-1,y],[x,y+1],[x,y-1]].each{|p|queue<<p if cells.delete(p)}
      end
      sizes<<queue.size
    end
    sizes.sort==[8,10,11,13]
  end

  def self.check(read,digest,name,sha,max)
    body=read.call(name)
    body if body.is_a?(String)&&body.bytesize.between?(1,max)&&digest.call(body)==sha
  end
  def self.hex?(value)
    value.is_a?(String)&&value.match?(/\A[a-f0-9]{64}\z/)
  end
  private_class_method :hex?,:check,:signed_grass?
end
