# Parked hosted same-guest title witness. Reads only native scene and save location.
module BlueMapIDRegionalIdentityQA
  ROOT = File.realpath(ENV.fetch("BLUE_MAPID_IDENTITY_PROOF"))
  NONCE = ENV.fetch("BLUE_MAPID_IDENTITY_NONCE")

  def self.need(condition, why)
    raise why unless condition
  end

  def self.mark(stage, value)
    path = File.join(ROOT, stage + ".txt")
    return if File.file?(path)
    File.open(path + ".tmp", "wbx") { |f| f.write("#{NONCE},#{value}\n") }
    File.rename(path + ".tmp", path)
  end

  def self.observe(p)
    m,r = p.method_id,p.self
    if p.event == :return && m == :pbCallTitle
      @intro = p.return_value
      mark("startup_dispatch","native")
    elsif p.event == :call && m == :main && @intro && r.equal?(@intro)
      @in_intro = true
      mark("intro_main","native")
    elsif @in_intro && [:return,:c_return].include?(p.event) && r.equal?(Input) && m == :update
      mark("intro_input","native")
    elsif p.event == :call && defined?(PokemonLoad_Scene) && r.is_a?(PokemonLoad_Scene) && m == :pbChoose
      need(r.method(:pbChoose).owner == BlueKantoTitle::Scene, "native installed title hook differs")
      commands = r.instance_variable_get(:@blue_kanto_commands)
      need(SaveData.get_newest_save_slot.nil? && commands.first == _INTL("New Game"),
           "startup discriminator received a nonempty save/profile")
      mark("title","New Game")
    elsif p.event == :call && ((r.equal?(Game) && [:start_new,:load,:save].include?(m)) ||
                               (defined?(Scene_Map) && r.is_a?(Scene_Map) && m == :main))
      raise "startup discriminator unexpectedly entered or attempted to modify gameplay"
    end
  rescue StandardError => e
    File.binwrite(File.join(ROOT,"error.txt"),e.full_message)
    exit! 1
  end

  def self.install
    saves = File.realpath(ENV.fetch("BLUE_MAPID_IDENTITY_SAVES"))
    need(NONCE.match?(/\A[0-9a-f]{32}\z/) &&
         %w[before candidate after].include?(File.basename(ROOT)) &&
         File.realpath(System.data_directory).casecmp?(saves) &&
         File.realpath(SaveData::SAVE_DIR).casecmp?(saves) &&
         SaveData.get_newest_save_slot.nil?,
         "startup discriminator save namespace refused")
    TRACE.enable
  end

  TRACE = TracePoint.new(:call,:return,:c_return) { |p| observe(p) }
end
