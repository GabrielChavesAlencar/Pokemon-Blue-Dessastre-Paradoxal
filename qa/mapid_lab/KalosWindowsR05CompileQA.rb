# Verified only by the hosted R05 compile receipt; no game session or award.
module BlueMapIDKalosR05CompileQA
  STAGE = "Data/blue-mapid-kalos-r05-stage".freeze
  WITNESS = "Data/blue-mapid-kalos-r05-proof.txt".freeze
  ERROR = "Data/blue-mapid-kalos-r05-native-error.txt".freeze
  READY = "Data/blue-kalos-post-viola-ready.txt".freeze
  R04 = "Data/blue-mapid-kalos-r04-native-stage".freeze
  TYPE = :BLUE_KALOS_SYCAMORE
  TRAINER = [TYPE,"Sycamore",0].freeze
  ROSTER = [
    [:BULBASAUR,10,[:TACKLE,:GROWL,:LEECHSEED,:VINEWHIP]],
    [:CHARMANDER,10,[:SCRATCH,:GROWL,:EMBER,:SMOKESCREEN]],
    [:SQUIRTLE,10,[:TACKLE,:TAILWHIP,:WATERGUN,:WITHDRAW]]
  ].freeze
  OWNED = [5022,5071,5099,5110].freeze
  KEEP = [5000,5001,5002,5003,5004,5005,5006,5007,5008,5009,5010,5106,5109,5111,5112,5139].freeze

  def self.need(test,message)
    raise message unless test
  end

  def self.readonly(path)
    need(File.file?(path) && !File.symlink?(path),"Nonregular R05 data path")
    File.binread(path)
  end

  def self.rebuild_records!
    GameData::TrainerType.load
    GameData::Trainer.load
    before_types=GameData::TrainerType::DATA.transform_values { |t| Marshal.dump(t) }
    before_trainers=GameData::Trainer::DATA.transform_values { |t| Marshal.dump(t) }
    need(before_types.size==836 && before_trainers.size==1961 &&
         !before_types.key?(TYPE) && !before_trainers.key?(TRAINER) &&
         before_trainers.key?([:BLUE_KALOS_VIOLA,"Viola",0]),
         "Missing exact trainer table after R04")
    sources=lambda do |base|
      common=Dir.glob("PBS/#{base}{,_*}.txt").select { |f| File.file?(f) && !File.symlink?(f) }.sort
      need(common.include?("PBS/#{base}.txt"),"Ordinary trainer PBS absent")
      [*common,"#{R04}/#{base}_kalos_opening.txt","#{STAGE}/#{base}_kalos_post_viola.txt"]
    end
    Compiler.send(:compile_trainer_types,*sources.call("trainer_types"))
    GameData::TrainerType.load
    Compiler.send(:compile_trainers,*sources.call("trainers"))
    GameData::Trainer.load
    types=GameData::TrainerType::DATA
    trainers=GameData::Trainer::DATA
    need((types.keys-before_types.keys)==[TYPE] &&
         before_types.all? { |k,body| Marshal.dump(types.fetch(k))==body },
         "An existing trainer type changed or extra type compiled")
    need((trainers.keys-before_trainers.keys)==[TRAINER] &&
         before_trainers.all? { |k,body| Marshal.dump(trainers.fetch(k))==body },
         "An existing trainer changed or extra trainer compiled")
    actual=GameData::Trainer.try_get(*TRAINER)
    need(actual && actual.pokemon.map { |r| r.values_at(:species,:level,:moves) }==ROSTER,
         "Compiled Sycamore roster or moves differ")
  end

  def self.page(event,expected)
    p=event.pages
    need(p.length==1 && p.first.trigger==0 && p.first.list.map(&:code)==[355,0] &&
         p.first.list.first.parameters==[expected],"Lab callback or trigger changed")
  end

  def self.native_mount!(nonce)
    need(ENV["BLUE_MAPID_KALOS_R05_NATIVE_NONCE"]==nonce &&
         nonce.match?(/\A[0-9a-f]{32}\z/) && !File.exist?(WITNESS) &&
         !File.exist?(READY) && defined?(BlueKalosPostViola) &&
         !BlueKalosPostViola.ready? && !BlueKalosPostViola.r04_open? &&
         !defined?(BlueKalosCamphrier),"Wrong R05 compiler context")
    old_index=readonly("Data/MapInfos.rxdata")
    index=load_data("Data/MapInfos.rxdata")
    old_tilesets=load_data("Data/Tilesets.rxdata")
    unchanged=KEEP.to_h { |mid| [mid,readonly("Data/Map#{mid}.rxdata")] }
    need(index.size==991 && index.key?(1074) && old_tilesets.size==219 &&
         load_data("Data/Map5008.rxdata").events.keys.sort==[1,2,3,4] &&
         load_data("Data/Map5109.rxdata").tileset_id==218 &&
         load_data("Data/Map5111.rxdata").events.empty? &&
         OWNED.all? { |mid| index.key?(mid) },"R04 predecessor or locked R06 changed")
    previous_city=load_data("Data/Map5099.rxdata")
    city=load_data("#{STAGE}/Map5099.rxdata")
    need(previous_city.events.keys==[2] && city.events.keys.sort==[1,2,3] &&
         Marshal.dump(previous_city.events.fetch(2))==Marshal.dump(city.events.fetch(2)),
         "Old R04 door was not kept")
    guard=city.events.fetch(3).pages.first.list
    need(guard.map(&:code)==[111,201,0,411,355,0,412,0] &&
         guard[0].parameters==[12,"BlueKalosCamphrier.r05_open?"] &&
         guard[1].parameters[1,3]==[5110,63,13],"R05 native arrival or lock differs")
    lab=load_data("#{STAGE}/Map5071.rxdata")
    need(lab.width==21 && lab.height==17 && lab.tileset_id==214 &&
         lab.events.keys.sort==[1,301,302] &&
         lab.events[302].id==302 && lab.events[302].name=="KALOS_PROF_SYCAMORE" &&
         [lab.events[302].x,lab.events[302].y]==[10,3],"Approved lab ownership changed")
    page(lab.events[301],"BlueKalosPostViola.reception")
    page(lab.events[302],"BlueKalosPostViola.sycamore")
    route=load_data("#{STAGE}/Map5110.rxdata")
    tile=load_data("#{STAGE}/Tilesets.rxdata")
    need(route.width==65 && route.height==40 && route.tileset_id==219 &&
         route.events.keys.sort==[1,2] &&
         tile.size==220 && tile[-1].id==219 &&
         Marshal.dump(tile.take(219))==Marshal.dump(old_tilesets),
         "Not an append-only native route/tile mount")
    rebuild_records!
    load "#{STAGE}/KalosCamphrier.rb"
    need(defined?(BlueKalosCamphrier) && !BlueKalosCamphrier.r05_open? &&
         !BlueKalosCamphrier.r06_open?,"A story gate opened before any actual play")
    OWNED.each do |mid|
      name="Map#{mid}.rxdata"
      File.binwrite("Data/#{name}",readonly("#{STAGE}/#{name}"))
    end
    File.binwrite("Data/Tilesets.rxdata",readonly("#{STAGE}/Tilesets.rxdata"))
    need(unchanged.all? { |mid,bytes| readonly("Data/Map#{mid}.rxdata")==bytes } &&
         readonly("Data/MapInfos.rxdata")==old_index,"Native R05 altered unrelated maps")
    File.open(READY,"wbx") { |f| f.write(BlueKalosPostViola::READY_VALUE+"\n") }
    need(BlueKalosPostViola.ready? && !BlueKalosCamphrier.r05_open? &&
         !BlueKalosCamphrier.r06_open?,"Native readiness opened a route or is not recognized")
    File.open(WITNESS,"wbx") { |f| f.write([nonce,991,20,219,836,1961,1,1].join(",")+"\n") }
  end
end
