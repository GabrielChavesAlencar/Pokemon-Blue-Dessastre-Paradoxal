# W07b2 CI observer. No replacement Main, no SaveData path patches, and no
# direct Game.start_new / Game.load calls. Inputs confirm the native menu's
# first option, and native Game.save creates one synthetic slot after New Game.
module BlueMapIDNativeObserver
  OWNER = ".blue-mapid-lab-owner"
  PROTOCOL = "blue-mapid-lab-launcher-v1\n"
  ROOT = ENV.fetch("BLUE_MAPID_LAB_SAVE_DIR")
  APP = ENV.fetch("BLUE_MAPID_LAB_APP_DIR")
  INSTALL = ENV.fetch("BLUE_MAPID_LAB_INSTALL_DIR")
  LAUNCHER = Integer(ENV.fetch("BLUE_MAPID_LAB_PARENT_PID"))

  def self.require_true(test, note)
    raise(note) unless test
  end

  def self.same_path(a,b)
    File.realpath(a).downcase == File.realpath(b).downcase
  end

  def self.native_root
    require_true(ENV["BLUE_MAPID_LAB_RUNTIME_KIND"] == "native-donor-observed", "unowned native test")
    [ROOT, APP, INSTALL].each do |p|
      owner = File.join(p, OWNER)
      require_true(!File.symlink?(p) && File.file?(owner) && !File.symlink?(owner) &&
                   File.binread(owner) == PROTOCOL, "unowned Lab root")
    end
    require_true(same_path(ROOT, System.data_directory), "native runtime resolved a different app identity")
    require_true(same_path(Dir.pwd, File.join(INSTALL, "runtime")), "native runtime CWD not owned")
  end

  def self.diag(label)
    File.binwrite(File.join(APP,"trace-#{LAUNCHER}.txt"),label+"\n")
  end

  def self.check_pause_entry
    native_root
    require_true(SaveData.const_defined?(:SAVE_DIR) && same_path(ROOT,SaveData::SAVE_DIR), "default SaveData path differs")
    @slot_name = SaveData::MANUAL_SLOTS.fetch(0)
    require_true(@slot_name == "File A", "pinned donor manual slot changed")
    @slot = SaveData.get_full_path(@slot_name)
    require_true(same_path(File.dirname(@slot),ROOT), "native slot escaped Lab root")
    require_true(!File.symlink?(@slot), "redirected synthetic slot")
    @old = File.file?(@slot) ? File.binread(@slot) : nil
    require_true(!@old || @old.start_with?("\x04\x08".b), "unexpected native slot format")
  end

  def self.consume_confirm(site)
    return false unless (@title_ready && site=="update") || (@menu_ready && site=="pbChoose")
    if @menu_ready && site=="pbChoose"
      @menu_ready = false
      @menu_sent = true
      diag("menu_confirm")
    else
      @title_ready = false
      @title_sent = true
      diag("title_confirm")
    end
    true
  end

  module ConfirmationInput
    def trigger?(button)
      site = caller_locations(1, 1).first.base_label
      if (button == Input::C || button == Input::USE) && BlueMapIDNativeObserver.consume_confirm(site)
        return true
      end
      super
    end
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.observe(action)
    require_true(@title_sent && @menu_sent && @slot, "native title/menu confirmation missing")
    require_true(($scene.is_a?(Scene_Map) && $game_map.width > 0 && position[0].is_a?(Integer) && position[0] > 0),
                 "native field did not start")
    if action == "create"
      require_true(@old.nil? && !File.exist?(@slot), "not an empty synthetic slot")
      $player.name = "Lab W07"
      $player.money = 731
      require_true(Game.save(@slot_name, safe: true) && File.file?(@slot) && File.size(@slot)>100,
                   "native save command failed")
    else
      require_true(@old && @old == File.binread(@slot) && $player.name=="Lab W07" && $player.money==731,
                   "native Continue did not restore the same synthetic bytes/state")
    end
    native_root
    note = [action, LAUNCHER, Process.pid, File.realpath(System.data_directory), File.realpath(SaveData::SAVE_DIR),
            File.basename(@slot), *position, $player.money].join("\n") + "\n"
    dest = File.join(APP, "native-#{LAUNCHER}.txt")
    File.open(dest, "wbx") { |f| f.write(note) }
    exit
  end


  module TitleLifecycle
    def update(...)
      BlueMapIDNativeObserver.title_ready
      super
    end
  end

  module MenuLifecycle
    def pbChoose(commands, continue_index)
      BlueMapIDNativeObserver.menu_ready(commands, continue_index, _INTL("New Game"))
      choice = super
      BlueMapIDNativeObserver.require_true(choice == 0, "native menu selected an unexpected entry")
      choice
    end
  end

  module GameLifecycle
    def start_new(...)
      super.tap { BlueMapIDNativeObserver.field_ready("create") }
    end

    def load(...)
      super.tap { BlueMapIDNativeObserver.field_ready("reopen") }
    end
  end

  module FieldLifecycle
    def main(...)
      BlueMapIDNativeObserver.observe_field
      super
    end
  end

  def self.title_ready
    diag("title")
    @title_ready = true unless @title_sent
  end

  def self.menu_ready(commands, continue_index, new_game)
    check_pause_entry
    correct_entry = if @old
                      continue_index == 0 && commands.first.include?(@slot_name)
                    else
                      continue_index == -1 && commands.first == new_game
                    end
    require_true(correct_entry, "unexpected first entry in the native load menu")
    diag("load_menu")
    @menu_ready = true
  end

  def self.field_ready(action)
    @branch = action
    diag(action == "create" ? "game_create" : "game_reopen")
  end

  def self.observe_field
    return unless @branch
    diag("native_field_" + @branch)
    observe(@branch)
  end

  def self.attach
    require_true(defined?(ModularTitle) && defined?(Scene_Intro) &&
                 defined?(PokemonLoad_Scene) && defined?(Scene_Map) && defined?(Game),
                 "required native title and save entry points were not loaded")
    Scene_Intro.prepend(TitleLifecycle)
    PokemonLoad_Scene.prepend(MenuLifecycle)
    Game.singleton_class.prepend(GameLifecycle)
    Scene_Map.prepend(FieldLifecycle)
    Input.singleton_class.prepend(ConfirmationInput)
    diag("native_observer_ready")
  end

  native_root
  diag("native_preload")
  # The donor loads its real animated title and multi-save overrides in
  # PluginManager.runPlugins. Observe a single return, then detach before
  # graphics, input and game state begin.
  PLUGINS_RETURN = TracePoint.new(:return) do |event|
    next unless event.method_id == :runPlugins && defined?(PluginManager) &&
                event.self.equal?(PluginManager)
    event.disable
    attach
  end
  PLUGINS_RETURN.enable
end
