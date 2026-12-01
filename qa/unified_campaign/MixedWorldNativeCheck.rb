# Disposable hosted Windows anchor proof. No title, transfer, save or gameplay changes.
module MixedWorldNativeCheck
  REGIONS = %w[KANTO HOENN JOHTO].freeze
  STAGE = "Data/blue-mixed-native-stage.txt".freeze
  HOENN_RELOAD_REVISIONS = {
    "presentation_revision" => 1,
    "h14_currents_revision" => 1,
    "h14_ship_revision" => 1
  }.freeze

  def self.require!(condition, message)
    raise "Mixed Windows QA: #{message}" unless condition
  end

  def self.verify_reloaded_state(label, stored, observed)
    require!(observed.is_a?(Hash) && observed["initial"] == label && observed["current"] == label,
             "#{label}: estado regional após reload #{observed && observed.values_at('initial','current').inspect}")
    expected = stored
    if label == "HOENN"
      # The fresh fixture has no Hoenn history. LoadCurrentMaps refreshes its
      # cached map and marks these three installed revisions in memory.
      require!(!stored.key?("hoenn_pilot"), "HOENN: o slot inicial já contém estado do piloto.")
      expected = stored.merge("hoenn_pilot" => HOENN_RELOAD_REVISIONS)
    end
    changed = (observed.keys | expected.keys).reject do |key|
      observed.key?(key) && expected.key?(key) && observed[key] == expected[key]
    end.sort
    require!(observed == expected,
             "#{label}: campos divergentes #{changed.inspect}; " +
             "esperado #{expected.slice(*changed).inspect}; observado #{observed.slice(*changed).inspect}")
  end

  def self.isolate_save_directory
    root = File.realpath(ENV.fetch("BLUE_JOHTO_QA_PROFILE"))
    saves = File.realpath(File.join(root, "saves"))
    require!(File.dirname(saves).downcase == root.downcase && File.basename(saves) == "saves" &&
             Dir.empty?(saves), "pasta descartável de saves inválida")
    require!(SaveData.const_defined?(:SAVE_DIR, false), "Auto Multi Save não foi carregado")
    SaveData.send(:remove_const, :SAVE_DIR)
    SaveData.const_set(:SAVE_DIR, saves.freeze)
    @saves = saves
  end

  def self.parse(path)
    raw = File.binread(path, 1024)
    lines = raw.split("\n", -1)
    require!([6,7].include?(lines.length) && lines.pop == "" && lines.shift == "BLUE_MIXED_BOOT_CONFIG_V1",
             "contrato de configuração inválido")
    token = lines.shift
    require!(token.match?(/\A[0-9a-f]{24}\z/), "token inválido")
    labels = lines.length == 4 ? REGIONS + ["KALOS"] : REGIONS
    rows = lines.zip(labels).map do |line, label|
      f = line.split(",", -1)
      require!(f.length == 7 && f.shift == label &&
               f.all? { |n| n.match?(/\A(?:0|[1-9][0-9]{0,4})\z/) },"quarto inválido")
      [label, *f.map { |n| Integer(n, 10) }]
    end
    [token, rows]
  end

  def self.single_start(expected)
    label, mid, x, y = expected
    stage = label.downcase
    File.binwrite(STAGE, "#{stage}_before_new_game")
    # DECADES is used purely to avoid enabling a public region/menu override.
    # The only synthetic input is System's temporary initial coordinate.
    $data_system.start_map_id, $data_system.start_x, $data_system.start_y = mid, x, y
    if defined?(BlueRegionStart)
      require!(BlueRegionStart.request_initial("DECADES"), "New Game sem menu indisponível")
    end
    Game.start_new
    File.binwrite(STAGE, "#{stage}_before_render")
    scene = Scene_Map.new
    $scene = scene
    scene.createSpritesets
    Graphics.transition(0)
    scene.updateSpritesets
    Graphics.update
    observed = [label, $game_map.map_id, $game_player.x, $game_player.y,
                $game_map.width, $game_map.height, $game_map.tileset_id]
    require!(observed == expected, "#{label}: mapa, dimensão, tileset ou spawn divergente")
    require!($game_map.valid?(x, y) && $game_map.data[x,y,0] &&
             $game_map.metadata && $game_map.metadata.id == mid,
             "#{label}: não carregou tile e metadados compilados nessa posição")
    require!(Dir.empty?(@saves), "#{label}: gravou um save não solicitado")
    File.binwrite(STAGE, "#{stage}_passed")
    observed
  ensure
    scene.dispose if scene
  end

  def self.disposable_walk(token, start, name, wire)
    file = "Data/blue-mixed-#{name}.txt"
    return unless File.file?(file)
    lines = File.binread(file, 2048).split("\n", -1)
    require!(lines.length == 9 && lines.pop == "" && lines.shift == "BLUE_MIXED_#{wire}_V1" &&
             lines.shift == token, "contrato da caminhada mista inválido")
    rows = lines.map do |line|
      fields = line.split(",", -1)
      require!(fields.length == 7 && fields.all? { |n| n.match?(/\A(?:0|[1-9][0-9]{0,3})\z/) },
               "porta inválida na caminhada mista")
      fields.map { |n| Integer(n, 10) }
    end
    load "Data/blue-mixed-johto-player.rb"
    _, mid, x, y = start
    require!(rows[0][0] == mid && rows[-1][4] == mid, "trajeto não volta ao quarto inicial")
    $data_system.start_map_id, $data_system.start_x, $data_system.start_y = mid, x, y
    if defined?(BlueRegionStart)
      require!(BlueRegionStart.request_initial("DECADES"), "Novo Jogo misto indisponível")
    end
    Game.start_new
    scene = Scene_Map.new
    $scene = scene
    scene.createSpritesets
    Graphics.transition(0)
    scene.updateSpritesets
    Graphics.update
    rows.each_with_index do |(source, event, ex, ey, dest, dx, dy), index|
      File.binwrite(STAGE, "#{name}_door_#{index + 1}")
      observed = JohtoOpeningNativeCheck.cross(scene, {
        "source" => source, "event" => event, "threshold" => [ex,ey],
        "destination" => dest, "arrival" => [dx,dy]
      })
      require!(observed.fetch("arrived") == [dest,dx,dy] && observed.fetch("steps") > 0,
               "porta sem caminhada real")
    end
    require!(JohtoOpeningNativeCheck.position[0] == mid && Dir.empty?(@saves),
             "trajeto não voltou ao quarto ou gravou save")
    File.binwrite("Data/blue-mixed-#{name}-result.txt",
                  (["BLUE_MIXED_#{wire}_PROOF_V1", token] + lines).join("\n") + "\n")
  ensure
    scene.dispose if scene
  end

  def self.synthetic_save_matrix(token, rows)
    require!(File.binread("Data/blue-mixed-verify-synthetic-saves.txt", 32) == token,
             "Nonce do save sintético inválido.")
    names = BlueKantoTitle.start_region_names
    kalos = BlueKantoTitle::START_REGIONS.index { |entry| entry[0].start_with?("Kalos") }
    johto = BlueKantoTitle::START_REGIONS.index { |entry| entry[1] == :johto }
    require!(kalos && johto && names[kalos].include?("indispon") &&
             names[johto].include?("instala") && !BlueRegionStart.request_initial("KALOS") &&
             !BlueRegionStart.request_initial("JOHTO"),
             "O menu liberou mapa sem um recibo regional de instalação.")
    slots = {}
    rows.each do |label, mid, x, y|
      File.binwrite(STAGE, "save_synthetic_#{label.downcase}")
      SaveData.mark_values_as_unloaded
      $data_system.start_map_id, $data_system.start_x, $data_system.start_y = mid, x, y
      require!(BlueRegionStart.request_initial("DECADES"), "Escopo sintético de início indisponível.")
      Game.start_new
      require!([$game_map.map_id, $game_player.x, $game_player.y] == [mid,x,y],
               "Spawn regional antes do save sintético divergente.")
      # The menu is deliberately not unlocked. Tag the known synthetic
      # starting state so load can prove the four labels remain independent.
      isolated = BlueRegions.new_state(label)
      $PokemonGlobal.blue_regions = isolated
      slot = "Blue Mixed QA #{label}"
      path = File.expand_path(SaveData.get_full_path(slot))
      require!(File.dirname(path).downcase == @saves.downcase &&
               File.basename(path) == "#{slot}.rxdata" && !File.exist?(path) &&
               !File.symlink?(path),"Slot sintético inválido ou já existente.")
      require!(Game.save(slot),"O salvamento sintético não foi gravado.")
      stat = File.lstat(path)
      require!(stat.file? && !stat.symlink? && stat.nlink==1 &&
               (1..67_108_864).cover?(stat.size),"Arquivo de save sintético inválido.")
      slots[label]=[path,File.binread(path),Marshal.load(Marshal.dump(isolated))]
    end
    rows.reverse_each do |label, mid, x, y|
      File.binwrite(STAGE, "reload_synthetic_#{label.downcase}")
      path, raw, expected = slots.fetch(label)
      saved = SaveData.read_from_file(path)
      require!(saved.is_a?(Hash),"Slot sintético não retornou um save nativo.")
      require!(saved[:global_metadata]&.blue_regions == expected,
               "#{label}: estado gravado difere do estado anterior ao reload.")
      SaveData.mark_values_as_unloaded
      Game.load(saved)
      actual_location=[$game_map.map_id,$game_player.x,$game_player.y]
      observed=BlueRegions.snapshot
      require!(actual_location==[mid,x,y],
               "#{label}: posição esperada #{[mid,x,y].inspect}; observada #{actual_location.inspect}")
      require!(File.binread(path)==raw, "#{label}: reabrir alterou os bytes do arquivo.")
      verify_reloaded_state(label, expected, observed)
    end
    require!(slots.values.all? { |path, raw, _| File.binread(path)==raw } &&
             Dir.children(@saves).sort == slots.values.map{|row| File.basename(row[0])}.sort,
             "Há saves extras na pasta descartável.")
    File.binwrite(STAGE, "synthetic_saves_verified")
    File.binwrite("Data/blue-mixed-synthetic-saves-proof.txt",
                  (["BLUE_MIXED_SYNTHETIC_SAVE_PROOF_V1",token] + rows.map{|r|r[0]}).join("\n")+"\n")
  end

  def self.run(config_file, result)
    original = [$data_system.start_map_id, $data_system.start_x, $data_system.start_y]
    token, rows = parse(config_file)
    require!(rows.map { |r| r[1] }.uniq.length == rows.length, "duas regiões apontam para o mesmo mapa")
    begin
      observed = rows.map { |row| single_start(row) }
      disposable_walk(token, rows.fetch(2), "new-bark", "NEW_BARK")
      if rows.length==4
        disposable_walk(token, rows.fetch(3), "kalos-opening", "KALOS_OPENING")
        if File.file?("Data/blue-mixed-verify-synthetic-saves.txt")
          synthetic_save_matrix(token, rows)
        end
      end
      lines = ["BLUE_MIXED_BOOT_PROOF_V1", token, *observed.map { |row| row.join(",") }]
      File.binwrite(result, lines.join("\n") + "\n")
    ensure
      $data_system.start_map_id, $data_system.start_x, $data_system.start_y = original
    end
  end
end
