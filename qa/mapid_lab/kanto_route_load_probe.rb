# INACTIVE: hosted Kanto seam observer for the installed MapID runtime.
# Not imported by the game, the installer or any enabled workflow.
module BlueMapIDKantoRouteProbe
  REV = /\A[0-9a-f]{40}\z/
  NONCE = /\A[0-9a-f]{32}\z/
  BRANCH = "refs/heads/qa/mapid-kanto-route-load-native".freeze
  REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal".freeze
  DIRECTIONS = { [348,352]=>2, [352,348]=>8 }.freeze
  HOOKS = %i[setup autoplay autoplayAsCue apply_map kanto_integrated auto_deposit].freeze
  POST_FRAMES = 72
  EDGE_COUNT = 16

  def self.need(ok, why)
    raise "Kanto seam proof: #{why}" unless ok
  end

  def self.guard!(proof, saves, revision, geometry, nonce, label)
    need(ENV["GITHUB_ACTIONS"] == "true" && ENV["RUNNER_OS"] == "Windows" &&
         ENV["RUNNER_ENVIRONMENT"] == "github-hosted" && ENV["GITHUB_REPOSITORY"] == REPO &&
         ENV["GITHUB_REF"] == BRANCH && ENV["BLUE_MAPID_KANTO_ROUTE_NATIVE_AUTHORIZED"] == "1",
         "authorized disposable Windows runner only")
    need(REV.match?(revision) && /\A[0-9a-f]{64}\z/.match?(geometry) && NONCE.match?(nonce) &&
         %w[before candidate after].include?(label), "unbound fixture identity")
    runner = File.realpath(ENV.fetch("RUNNER_TEMP")).tr("\\", "/").downcase
    canonical_proof = File.realpath(proof).tr("\\", "/").downcase
    canonical_saves = File.realpath(saves).tr("\\", "/").downcase
    need(canonical_proof.start_with?(runner + "/") && canonical_saves.start_with?(canonical_proof + "/") &&
         canonical_saves == File.realpath(SaveData::SAVE_DIR).tr("\\", "/").downcase &&
         Dir.empty?(saves), "not the specified empty save namespace")
    need(ENV["ALSOFT_DRIVERS"] == "null" && ENV["GALLIUM_DRIVER"] == "llvmpipe",
         "mismatched hosted renderer/audio controls")
  end

  def self.us
    Process.clock_gettime(Process::CLOCK_MONOTONIC, :microsecond)
  end

  def self.frame(tick)
    return unless @trace
    previous = @trace[:last_frame]
    @trace[:gaps] << tick - previous if previous
    @trace[:last_frame] = tick
  end

  def self.hook(key)
    current = @trace
    return yield unless current
    start = us
    begin
      yield
    ensure
      bin = current[:hooks].fetch(key)
      bin[0] += 1
      bin[1] += us - start
    end
  end

  module FrameHooks
    def update(...)
      BlueMapIDKantoRouteProbe.frame(BlueMapIDKantoRouteProbe.us)
      super
    end
  end

  module MapHooks
    def setup(...)
      BlueMapIDKantoRouteProbe.hook(:setup) { super }
    end

    def autoplay(...)
      BlueMapIDKantoRouteProbe.hook(:autoplay) { super }
    end

    def autoplayAsCue(...)
      BlueMapIDKantoRouteProbe.hook(:autoplayAsCue) { super }
    end
  end

  module MusicHooks
    def apply_map(...)
      BlueMapIDKantoRouteProbe.hook(:apply_map) { super }
    end
  end

  module GateHooks
    def kanto_integrated?(...)
      BlueMapIDKantoRouteProbe.hook(:kanto_integrated) { super }
    end
  end

  module DepositHooks
    def auto_deposit(...)
      BlueMapIDKantoRouteProbe.hook(:auto_deposit) { super }
    end
  end

  # Capture the native call, not merely the map metadata. This records only
  # in memory; the QA job must enable these hooks before Game.start_new.
  def self.engine_track(name)
    return nil unless name.is_a?(String)
    name.tr("\\", "/").sub(/\AAudio\/BGM\//, "").sub(/\.(?:ogg|mp3|wav|mid|midi)\z/i, "")
  end

  module AudioHooks
    def bgm_play(*args, **kwargs, &block)
      result = super
      played = BlueMapIDKantoRouteProbe.engine_track(args.first)
      BlueMapIDKantoRouteProbe.instance_variable_set(:@engine_audio, played)
      if played && !played.empty?
        n = BlueMapIDKantoRouteProbe.instance_variable_get(:@engine_starts).to_i
        BlueMapIDKantoRouteProbe.instance_variable_set(:@engine_starts,n+1)
      end
      result
    end

    def bgm_stop(...)
      result = super
      BlueMapIDKantoRouteProbe.instance_variable_set(:@engine_audio, nil)
      result
    end
  end

  def self.install!
    [
      [Graphics.singleton_class, FrameHooks],
      [Audio.singleton_class, AudioHooks],
      [Game_Map, MapHooks],
      [BlueMusic.singleton_class, MusicHooks],
      [BlueRegionStart.singleton_class, GateHooks],
      [BlueRegionalPolicy.singleton_class, DepositHooks]
    ].each { |klass, mod| klass.prepend(mod) unless klass.ancestors.include?(mod) }
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  # Exact state and party are synthesized by the runner. Verify there is no
  # implicit field transfer, save, progression, party/PC or checkpoint change.
  def self.quiet?
    !pbMapInterpreterRunning? && !$game_temp.player_transferring &&
      !$game_temp.in_battle && !$game_temp.message_window_showing &&
      !$game_player.jumping? && !$game_player.through && !$DEBUG
  end

  def self.snapshot
    Marshal.dump([$PokemonGlobal.blue_regions, BlueRegionalRespawn.checkpoint,
                  $game_switches, $game_self_switches, $bag, $player.party, $PokemonStorage])
  end

  def self.native_frame(scene)
    need($scene.equal?(scene) && quiet?, "menu, battle, forced movement or transfer on dry edge")
    Graphics.update
    Input.update
    scene.send(:update)
  end

  def self.step(direction, destination, scene)
    deadline = us + 5_000_000
    $game_player.move_generic(direction, true)
    loop do
      native_frame(scene)
      return if position == destination && !$game_player.moving?
      need(us < deadline, "stock movement did not reach exact tile #{destination.inspect}; saw #{position.inspect}")
    end
  end

  def self.cell?(point)
    point.is_a?(Array) && point.size == 3 && point.all? { |n| n.instance_of?(Integer) && n >= 0 }
  end

  def self.audio_name(expected)
    track = BlueMusic.current_bgm
    if expected==["__NO_MAP_CUE__",0,100]
      raw_map = $game_map.instance_variable_get(:@map)
      need(raw_map && !raw_map.autoplay_bgm && @engine_audio.nil? &&
           (track.nil? || track.name.to_s.empty?), "unexpected map cue in the verified silent pair")
      return ["__NO_MAP_CUE__",0,100]
    end
    need(track && track.volume > 0 && $PokemonSystem.bgmvolume > 0, "outdoor BGM is silent")
    name = track.name
    need(name.is_a?(String) && !name.empty? && name.bytesize <= 200 && !name.match?(/[\t\r\n]/),
         "invalid native BGM identity")
    position = Audio.bgm_pos
    need(engine_track(name) == @engine_audio && position.is_a?(Numeric) &&
         position.finite? && position > 0, "native player did not render the chosen field BGM")
    [name, track.volume, track.pitch]
  end

  def self.edge(index, fixture, scene, saves)
    start, from, to, direction, approach, expected = fixture.values_at(
      :start, :from, :to, :direction, :approach, :expected_audio)
    phase = (index == 0 ? "approach" : "warm")
    need([start,from,to].all? { |point| cell?(point) } && position == start &&
         start.first == from.first && DIRECTIONS[[from.first,to.first]] == direction &&
         (index.even? ? from.first == 348 : from.first == 352) &&
         quiet? && !$game_player.moving? && $PokemonGlobal.blue_regions["current"] == "KANTO",
         "dry seam, phase, route, or starting tile differs")
    need(approach.is_a?(Array) && approach.size <= 24 &&
         (index.zero? ? !approach.empty? : (approach.empty? && start == from)),
         "only the initial approach may contain in-map steps")
    need(approach.all? { |entry|
      entry.is_a?(Array) && entry.size == 2 && [2,4,6,8].include?(entry[0]) &&
        cell?(entry[1]) && entry[1].first == from.first
    }, "not a dry approach on the source map")
    need(Dir.empty?(saves), "existing save or autosave")
    factory = $map_factory
    neighbor = factory.maps.compact.any? { |map| map.map_id == to.first } ? 1 : 0
    before = snapshot
    starts = @engine_starts.to_i
    if index.positive?
      need(audio_name(@last_audio) == @last_audio, "previous landing cue did not persist")
    end
    need(!@trace, "nested samples")
    @trace = { :last_frame=>nil, :gaps=>[], :hooks=>HOOKS.to_h { |key| [key,[0,0]] } }
    begin
      native_frame(scene)
      approach.each { |d,goal| step(d,goal,scene) }
      need(position == from, "wrong approach end")
      step(direction,to,scene)
      POST_FRAMES.times { native_frame(scene) }
      captured = @trace
    ensure
      @trace = nil
    end
    need(position == to && !$game_player.moving? && quiet? &&
         $map_factory.equal?(factory) && Dir.empty?(saves) && snapshot == before,
         "landing, save, checkpoint, lock, team or region mutated")
    @last_audio = audio_name(expected)
    need(@engine_starts.to_i==starts,"unexpected audio start during silent edge") if expected==["__NO_MAP_CUE__",0,100]
    need(@last_audio == expected, "wrong installed BGM, volume or pitch at #{to.inspect}")
    gaps = captured.fetch(:gaps)
    need(gaps.size.between?(POST_FRAMES,900) && gaps.all? { |value| value > 0 }, "bad frame evidence")
    fields = [index,phase,start.join(","),from.join(","),to.join(","),direction,neighbor,
              *@last_audio,gaps.join(","),*captured.fetch(:hooks).values.flatten]
    (["E"] + fields).join("\t")
  end

  # Fixtures must be identical for A/B/A and separately authenticated before
  # starting this observer. No file reads/writes inside timed frame callbacks.
  def self.run!(proof:, saves:, revision:, geometry:, nonce:, label:, fixtures:)
    guard!(proof,saves,revision,geometry,nonce,label)
    need(fixtures.is_a?(Array) && fixtures.size == EDGE_COUNT, "expected 8 paired round trips")
    need($scene.is_a?(Scene_Map) && GameData::MapMetadata.try_get(348) &&
         GameData::MapMetadata.try_get(352) && BlueRegionStart.kanto_integrated?,
         "not the installed remapped Kanto field")
    install!
    cfg = [Graphics.width, Graphics.height, Graphics.frame_rate, $PokemonSystem.bgmvolume]
    need(cfg.all? { |n| n.instance_of?(Integer) && n > 0 }, "missing display/audio settings")
    lines = [["KANTO_ROUTE_EDGE_V1",label,revision,geometry,nonce,cfg.join(",")].join("\t")]
    basestate = snapshot
    begin
      fixtures.each_with_index do |fixture, i|
        lines << edge(i,fixture,$scene,saves)
      end
      need(Dir.empty?(saves) && snapshot == basestate, "paired run changed persistent state")
      path = File.join(proof,"kanto-route-frames.tsv")
      File.open(path,"wbx") { |out| out.write(lines.join("\n") + "\n") }
    ensure
      @trace = @last_audio = nil
    end
  end
end
