# Signed local Android QA adapter for the existing Kalos runtime.
module BlueKalosAndroidPort
  EDITION = "Y".freeze # Match the current Windows MapID Lab launcher.
  ROOT = "Data/blue-kalos-android-port".freeze
  def self.log(line)
    File.open("#{ROOT}/runtime-check.txt","ab") { |f| f.puts(line) }
  end

  def self.read_packet(expected)
    manifest = "#{ROOT}/verified-inputs.txt"
    digest = BlueMapIDKalosStartSeal.crypto
    raise "Android port receipt unavailable" unless digest && File.file?(manifest) && !File.symlink?(manifest)
    bytes = File.binread(manifest)
    raise "Android port manifest digest differs" unless digest.sha256(bytes) == expected
    files = {}
    bytes.each_line do |line|
      path, hash = line.chomp.split("=",2)
      raise "Unexpected port packet path" unless path&.match?(/\A(?:Data|Graphics)\/[A-Za-z0-9_ .\/-]+\z/) &&
        !path.split("/").include?("..") && !files.key?(path) && hash&.match?(/\A[0-9a-f]{64}\z/)
      raise "Unexpected port file #{path}" unless File.file?(path) && !File.symlink?(path) &&
        digest.sha256(File.binread(path)) == hash
      files[path] = hash
    end
    raise "Incomplete port dependencies" if files.size < 30
    files.freeze
  end

  def self.collect_rows(kind, method, paths)
    raise "Missing compiler inputs" if paths.empty? || paths.any? { |p| !@verified.key?(p) }
    data = kind::DATA
    previous = data.dup
    sc = kind.singleton_class
    saver = kind.method(:save) if sc.instance_methods(false).include?(:save)
    sc.send(:define_method, :save) {}
    begin
      Compiler.send(method, *paths)
      data.dup
    ensure
      if saver
        sc.send(:define_method, :save, saver)
      else
        sc.send(:remove_method, :save)
      end
      data.replace(previous)
    end
  end

  def self.install_trainers!
    types = @verified.keys.grep(%r{/trainer_types_kalos_(?:roads|couriway|snowbelle_approach|snowbelle_gym|glittering|autumn_routes|r14|anistar|frost_cavern|laverre_trail|power_generator|power_plant|prism)\.txt\z})
    teams = @verified.keys.grep(%r{/trainers_kalos_(?:roads|final_roads|couriway|snowbelle_approach|snowbelle_gym|glittering|r14|anistar|frost_cavern|laverre_trail|power_generator|power_plant|prism)\.txt\z})
    tt = GameData::TrainerType::DATA
    tr = GameData::Trainer::DATA
    old_types, old_trainers = tt.dup, tr.dup
    begin
      names = collect_rows(GameData::TrainerType, :compile_trainer_types, types)
      raise "Trainer types outside Kalos" unless names.size >= 18 &&
        names.all? { |id,val| id.to_s.start_with?("BLUE_KALOS_") && (!tt[id] || tt[id].name == val.name) }
      tt.merge!(names)
      roster = collect_rows(GameData::Trainer, :compile_trainers, teams)
      raise "Kalos teams incomplete" unless roster.size >= 37 &&
        roster.values.all? { |t| t.trainer_type.to_s.start_with?("BLUE_KALOS_") && tt.key?(t.trainer_type) }
      tr.merge!(roster)
      log("kalos trainers: #{names.size} types / #{roster.size} teams")
    rescue
      tt.replace(old_types)
      tr.replace(old_trainers)
      raise
    end
  end

  def self.encounter_files(edition)
    raise "Invalid Kalos edition" unless %w[X Y].include?(edition)
    k=edition.downcase
    %W[
      Data/blue-mapid-kalos-xy-stage/encounters_#{k}.txt
      Data/blue-mapid-kalos-r12-stage/encounters_kalos_r12_#{k}.txt
      Data/blue-mapid-kalos-power-prism-stage/encounters_r14_#{k}.txt
      Data/blue-mapid-kalos-final-routes-stage/encounters_final_#{k}.txt
    ]
  end

  def self.install!(expected)
    raise "Android QA install not isolated" unless BlueKalosAndroidBoot.owned?
    @verified = read_packet(expected)
    install_trainers!
    providers = {
      "BlueKalosGlittering"=>"Data/blue-mapid-kalos-r08-stage/KalosGlittering.rb",
      "BlueKalosCyllage"=>"Data/blue-mapid-kalos-r08-stage/KalosCyllage.rb",
      "BlueKalosCoumarineCoast"=>"Data/blue-mapid-kalos-r12-stage/KalosCoumarineCoast.rb",
      "BlueKalosRoute12Surf"=>"Data/blue-mapid-kalos-r12-stage/KalosRoute12Surf.rb",
      "BlueKalosCouriway"=>"Data/blue-mapid-kalos-final-routes-stage/KalosCouriway.rb",
      "BlueKalosSnowbelleApproach"=>"Data/blue-mapid-kalos-final-routes-stage/KalosSnowbelleApproach.rb",
      "BlueKalosPokemonVillage"=>"Data/blue-mapid-kalos-final-routes-stage/KalosPokemonVillage.rb",
      "BlueKalosSnowbelleGym"=>"Data/blue-mapid-kalos-final-routes-stage/KalosSnowbelleGym.rb",
      "BlueKalosRoadTrainers"=>"Data/blue-mapid-kalos-road-trainers/KalosRoadTrainers.rb"
    }
    providers.each do |name,path|
      raise "Missing provider #{name}" unless @verified.key?(path)
      load path unless Object.const_defined?(name,false)
      raise "Provider did not register #{name}" unless Object.const_defined?(name,false)
    end
    load "Data/blue-mapid-kalos-final-routes-stage/KalosFinalRoutes.rb"
    load "#{ROOT}/KalosAndroidXYRuntime.rb"
    load "#{ROOT}/KalosAndroidXYHordes.rb"
    BlueKalosXYHordes.install!(EDITION, "Data/blue-mapid-kalos-xy-hordes", random_enabled: true)
    log("PORT_Y_DATA_READY")
    true
  end
end
