# Scoped compile-only stage. Loads only after the real Windows compiler and
# the unchanged 20-door legacy mount. No test party, title, badge, or saves.
module BlueMapIDKalosNativeCompileOnly
  STAGE = "Data/blue-mapid-kalos-r04-native-stage".freeze
  WITNESS = "Data/blue-mapid-kalos-r04-native-proof.txt".freeze
  ACTORS = [5001,5004,5010].freeze
  EXTENSION = [5008,5099,5109].freeze
  TYPE_IDS = [:BLUE_KALOS_OPENING_TRAINER,:BLUE_KALOS_VIOLA].freeze
  TRAINER_KEYS = (
    %w[Austin Joey Anna Lise Oliver Ella Bridget Brighton David Zachary Charlotte].map do |name|
      [:BLUE_KALOS_OPENING_TRAINER,name,0]
    end + [[:BLUE_KALOS_VIOLA,"Viola",0]]
  ).freeze

  def self.need(ok, why)
    raise why unless ok
  end

  def self.prepare_tables!
    types = GameData::TrainerType::DATA
    trainers = GameData::Trainer::DATA
    before_types = types.transform_values { |e| Marshal.dump(e) }
    before_trainers = trainers.transform_values { |e| Marshal.dump(e) }
    need(before_types.size>40 && before_trainers.size>100 &&
         (before_types.keys & TYPE_IDS).empty? && (before_trainers.keys & TRAINER_KEYS).empty?,
         "Native Viola sources would shadow an existing trainer/type or lack stock")
    sources = lambda do |prefix|
      matches = Dir.glob("PBS/#{prefix}{,_*}.txt").select { |f| File.file?(f) }.sort
      need(matches.include?("PBS/#{prefix}.txt"), "Missing ordinary #{prefix} sources")
      matches + ["#{STAGE}/#{prefix}_kalos_opening.txt"]
    end
    Compiler.send(:compile_trainer_types,*sources.call("trainer_types"))
    GameData::TrainerType.load
    Compiler.send(:compile_trainers,*sources.call("trainers"))
    GameData::Trainer.load
    types=GameData::TrainerType::DATA
    trainers=GameData::Trainer::DATA
    need((types.keys-before_types.keys).sort==TYPE_IDS.sort &&
         before_types.all? { |key,bytes| Marshal.dump(types.fetch(key))==bytes },
         "Native Viola compilation changed an unrelated existing trainer type")
    need((trainers.keys-before_trainers.keys).sort==TRAINER_KEYS.sort &&
         before_trainers.all? { |key,bytes| Marshal.dump(trainers.fetch(key))==bytes },
         "Native Viola compilation changed an unrelated existing trainer")
    [before_types.size,before_trainers.size]
  end

  def self.apply!(counts,nonce)
    need(counts==[42,2,2,1,20] && ENV["BLUE_MAPID_SETUP_NONCE"]==nonce &&
         !File.exist?(WITNESS) && !File.exist?("Data/blue-kalos-post-viola-ready.txt") &&
         !File.exist?("Data/blue-kalos-opening-battle-ready.txt") &&
         File.file?("Data/PluginScripts.rxdata") &&
         defined?(BlueKalosOpening) && defined?(BlueKalosOpeningBattle) && defined?(BlueKalosPostViola),
         "Native Kalos compile prerequisites or proof path changed")
    counts_before=prepare_tables!
    index=File.binread("Data/MapInfos.rxdata")
    palettes=load_data("Data/Tilesets.rxdata")
    need(palettes.size==218,"Unexpected palette before native extension")
    ACTORS.each do |id|
      file="Map#{id}.rxdata"
      old=load_data("Data/#{file}")
      projected=load_data("#{STAGE}/#{file}")
      need(old.events.keys.all? { |key| Marshal.dump(projected.events.fetch(key))==Marshal.dump(old.events.fetch(key)) },
           "Viola source changed a legacy door")
      File.binwrite("Data/#{file}",File.binread("#{STAGE}/#{file}"))
    end
    File.open("Data/blue-kalos-opening-battle-ready.txt","wbx") { |f| f.write(BlueKalosOpeningBattle::READY_VALUE+"\n") }
    load "#{STAGE}/KalosWindowsR04Admission.rb"
    BlueMapIDKalosR04Admission.verify!(counts)
    EXTENSION.each do |id|
      file="Map#{id}.rxdata"
      old=load_data("Data/#{file}")
      projected=load_data("#{STAGE}/#{file}")
      need(old.events.keys.all? { |key| Marshal.dump(projected.events.fetch(key))==Marshal.dump(old.events.fetch(key)) },
           "R04 source changed an unrelated event")
      File.binwrite("Data/#{file}",File.binread("#{STAGE}/#{file}"))
    end
    File.binwrite("Data/Tilesets.rxdata",File.binread("#{STAGE}/Tilesets.rxdata"))
    later=load_data("Data/Tilesets.rxdata")
    need(later.size==219 && later[-1].id==218 &&
         Marshal.dump(later.take(218))==Marshal.dump(palettes) &&
         load_data("Data/Map5109.rxdata").tileset_id==218 &&
         [5010,5008,5099,5109,5110,5111].all? { |id| load_data("Data/MapInfos.rxdata").key?(id) } &&
         File.binread("Data/MapInfos.rxdata")==index, "Native R04 changed the original map index or palette allocation")
    need(load_data("Data/Map5110.rxdata").events.empty? && load_data("Data/Map5111.rxdata").events.empty? &&
         !File.exist?("Data/blue-kalos-post-viola-ready.txt") && !BlueKalosPostViola.r04_open?,
         "Native compile unexpectedly unlocked a map or a later battle")
    File.open(WITNESS,"wbx") { |io| io.write(([nonce,991,20,218,*counts_before,2,12].join(",")+"\n")) }
  end
end
