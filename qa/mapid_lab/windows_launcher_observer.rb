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
      return true if button == Input::USE && BlueMapIDNativeObserver.consume_confirm(caller_locations(1,1).first.base_label)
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
    @native_proof_written=true
    exit
  end


  EXCEPTIONS = %w[ArgumentError EOFError Errno::EACCES Errno::ENOENT IOError LoadError
                   MKXPError NameError NoMethodError RangeError RuntimeError SecurityError
                   SyntaxError SystemCallError SystemExit ThreadError TypeError ZeroDivisionError].freeze
  METHODS = %w[addImage addBitmap bitmap bitmap= initialize load_bitmap ensureBitmap
                initialize_copy main open_splash close_splash open_title_screen
                close_title_screen pictureWait render transition update trigger?
                consume_confirm pbResolveBitmap pbBGMPlay pbResolveAudioFile
                bgm_play pbStartLoadScreen pbChoose].freeze
  REFS = {"graphics/titles/splash1"=>"splash1","graphics/titles/splash2"=>"splash2",
          "graphics/titles/title"=>"title_background","graphics/titles/start"=>"title_prompt",
          "audio/bgm/title"=>"title_audio"}.freeze

  def self.intro_fault(e)
    return unless @intro_seen
    x=e.raised_exception
    return if x.is_a?(SystemExit) && @native_proof_written
    cls=x.class.name
    cls="other_exception" unless EXCEPTIONS.include?(cls)
    method=e.method_id.to_s
    method="other_method" unless METHODS.include?(method)
    # MKXP labels compiled Ruby scripts SectionNNN. Preserve the numerical
    # section and source line only, never an arbitrary path or exception text.
    section=(e.path.to_s[/\ASection([0-9]{1,4})\z/,1] || "other")
    line=e.lineno.to_i
    line=0 unless line.between?(1,99_999)
    message=x.message.to_s.byteslice(0,4096).scrub.downcase
    cue=case message
        when /wrong number of arguments/ then "argument_count"
        when /undefined method/ then "undefined_method"
        when /uninitialized constant/ then "undefined_constant"
        when /could not (open|find)|no such file|file not found|cannot open|does not exist/ then "file_not_found"
        when /unable to (load|decode)|failed to (load|decode)|error loading/ then "asset_decode"
        when /audio|openal|sound|\.ogg/ then "audio"
        when /opengl|renderer|texture|bitmap|surface|framebuffer/ then "graphics"
        when /unexpected|syntax error/ then "unexpected_value"
        else "unclassified"
        end
    refs=REFS.values_at(*REFS.keys.select { |k| message.tr("\\","/").include?(k) })
    ref=refs.empty? ? "none" : refs.join("+")
    record=[cls,section,line,method,cue,ref].join("|")
    @faults ||= []
    return if @faults.include?(record) || @faults.size>=10
    @faults << record
    dest=File.join(APP,"fault-#{LAUNCHER}.txt")
    File.binwrite(dest,@faults.join("\n")+"\n")
  rescue StandardError
    # A trace listener may not replace the actual native exception.
    nil
  end

  def self.on_trace(e)
    return intro_fault(e) if e.event==:raise
    if @intro_seen && !@intro_initialized && [:transition,:transition_KGC_SpecialTransition].include?(e.method_id) &&
       defined?(Graphics) && e.self.equal?(Graphics)
      case e.event
      when :call then diag("intro_transition_wrapper_call")
      when :return then diag("intro_transition_wrapper_return")
      when :c_call then diag("intro_transition_c_call")
      when :c_return then diag("intro_transition_c_return")
      end
    end
    if @intro_seen && [ :print, :p, :msgbox, :msgbox_p ].include?(e.method_id) &&
       [ :c_call, :c_return ].include?(e.event)
      diag(e.event==:c_call ? "stock_modal_api_enter" : "stock_modal_api_return")
    end
    if @intro_seen && !@intro_initialized && [:call,:c_call,:c_return].include?(e.event) &&
       e.method_id==:new && defined?(IntroEventScene) && e.self.equal?(IntroEventScene)
      diag(e.event==:c_return ? "intro_event_new_return" : "intro_event_new_enter")
    end
    return if [:c_call,:c_return].include?(e.event)
    case [e.event,e.method_id,e.defined_class.to_s]
    when [:call,:mainFunctionDebug,"Object"]
      diag("stock_main")
    when [:return,:set_up_system,"#<Class:Game>"]
      diag("stock_system")
    when [:call,:main,"Scene_Intro"]
      @intro_seen=true
      diag("stock_intro")
      STOCK_INTRO_LINES.enable
    when [:call,:initialize,"IntroEventScene"]
      @intro_initialized=true
      STOCK_INTRO_LINES.disable
      diag("intro_initialize")
    when [:call,:open_splash,"IntroEventScene"]
      diag("intro_splash")
    when [:call,:open_title_screen,"IntroEventScene"]
      diag("title_rendering")
    when [:call,:pbStartLoadScreen,"PokemonLoadScreen"]
      diag("stock_load_screen")
    when [:return,:open_title_screen,"IntroEventScene"]
      diag("title")
      @title_ready = true unless @title_sent
    when [:call,:pbChoose,"PokemonLoad_Scene"]
      check_pause_entry
      diag("load_menu")
      @menu_ready = true
    end
    if e.event == :return && defined?(Game) && e.self.equal?(Game)
      case e.method_id
      when :start_new then @branch="create"; diag("game_create")
      when :load then @branch="reopen"; diag("game_reopen")
      end
    end
    if e.event == :call && e.method_id == :main && @branch && defined?(Scene_Map) && e.self.is_a?(Scene_Map)
      diag("native_field_"+@branch)
      observe(@branch)
    end
  end

  # Write only in the checked app namespace, even when boot paths disagree.
  app_marker = File.join(APP, OWNER)
  require_true(!File.symlink?(APP) && File.file?(app_marker) && !File.symlink?(app_marker) &&
               File.binread(app_marker)==PROTOCOL, "invalid observer diagnostic destination")
  diag("observer_active")
  begin
    native_root
  rescue RuntimeError => e
    diag(e.message.include?("different app identity") ? "native_root_mismatch" : "native_observer_guard_failed")
    raise
  end
  diag("native_preload")
  Input.singleton_class.prepend(ConfirmationInput)
  STOCK_INTRO_LINES = TracePoint.new(:line) do |e|
    if e.method_id==:main && e.defined_class.to_s=="Scene_Intro" &&
       ["Section320","UI_SplashesAndTitleScreen"].include?(e.path.to_s)
      label={124=>"intro_source_transition",125=>"intro_source_event_allocate",
             126=>"intro_source_event_main",127=>"intro_source_freeze"}[e.lineno]
      diag(label) if label
    end
  end
  TRACE = TracePoint.new(:call,:return,:raise,:c_call,:c_return) { |e| on_trace(e) }
  TRACE.enable
end
