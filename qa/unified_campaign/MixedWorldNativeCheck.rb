# Disposable hosted Windows anchor proof. No title, transfer, save or gameplay changes.
module MixedWorldNativeCheck
  REGIONS = %w[KANTO HOENN JOHTO].freeze
  STAGE = "Data/blue-mixed-native-stage.txt".freeze

  def self.require!(condition, message)
    raise "Mixed Windows QA: #{message}" unless condition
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
    require!(lines.length == 6 && lines.pop == "" && lines.shift == "BLUE_MIXED_BOOT_CONFIG_V1",
             "contrato de configuração inválido")
    token = lines.shift
    require!(token.match?(/\A[0-9a-f]{24}\z/), "token inválido")
    rows = lines.zip(REGIONS).map do |line, label|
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

  def self.run(config_file, result)
    original = [$data_system.start_map_id, $data_system.start_x, $data_system.start_y]
    token, rows = parse(config_file)
    require!(rows.map { |r| r[1] }.uniq.length == 3, "duas regiões apontam para o mesmo mapa")
    begin
      observed = rows.map { |row| single_start(row) }
      lines = ["BLUE_MIXED_BOOT_PROOF_V1", token, *observed.map { |row| row.join(",") }]
      File.binwrite(result, lines.join("\n") + "\n")
    ensure
      $data_system.start_map_id, $data_system.start_x, $data_system.start_y = original
    end
  end
end
