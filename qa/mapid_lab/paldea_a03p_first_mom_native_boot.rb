# No app entry point. Only loaded by parked A03p Windows fixture.
module PaldeaA03pFirstMomBoot
  HOME=PaldeaA03lHomeNative
  INTRO=PaldeaA03nPhysicalIntro
  MARKER="MAPID_PALDEA_A03P_FIRST_MOM_NATIVE_ACTION_NO_WRITE_OK"
  MESSAGES_PATH="Section088".freeze
  HOTFIX_PLUGIN="v21.1 Hotfixes".freeze
  HOTFIX_FILE="Misc bug fixes.rb".freeze
  HOTFIX_SITE="[#{HOTFIX_PLUGIN}] #{HOTFIX_FILE}".freeze

  # Permit a single Use only after the real letter-by-letter message has
  # finished. No trigger during walking, a menu, another message, or a pause.
  class DialogueGate
    attr_reader :shown,:used,:id
    def initialize(id=451)
      raise "unapproved prologue dialogue gate" unless [451,452,453].include?(id)
      @id=id
      @shown=@used=0
    end
    def watch(window,text,letterbyletter,commands)
      raise "not the exact one-line Mom dialogue" unless @shown==0 && !@window &&
        text==INTRO::LINES.fetch(@id) && letterbyletter==true && commands.nil?
      @window=window
      @shown+=1
      begin
        yield
      ensure
        @window=nil
      end
    end
    def dismiss?(key,use_key,caller_site)
      return false unless @window && @used==0 && key==use_key && caller_site &&
        caller_site.path==MESSAGES_PATH && caller_site.base_label=="pbMessageDisplay" && caller_site.lineno==641 &&
        !@window.busy? && @window.waitcount==0
      @used=1
      true
    end
  end

  module UseAtEndOfMessage
    def trigger?(key,*args,&block)
      gate=PaldeaA03pFirstMomBoot.live_gate
      return true if gate && gate.dismiss?(key,Input::USE,caller_locations(1,1).first)
      super
    end
  end
  module ExactMomWindow
    def pbMessageDisplay(window,message,letterbyletter=true,commandProc=nil,&block)
      gate=PaldeaA03pFirstMomBoot.live_gate
      return super unless gate
      gate.watch(window,message,letterbyletter,commandProc) { super(window,message,letterbyletter,commandProc,&block) }
    end
  end

  def self.live_gate
    return nil unless @gate && HOME.intro_ids.include?(@gate.id)
    id=@gate.id
    mid,_ax,_ay,x,y,d=INTRO::ROWS.fetch(id)
    return nil unless HOME::WALK.position==[mid,x,y] && $game_player.direction==d
    i=pbMapInterpreter
    e=$game_map.events[id]
    return nil unless e && i.running? && i.instance_variable_get(:@event_id)==id &&
      i.get_self.equal?(e) && $game_self_switches[[mid,id,"C"]]
    @gate
  end

  def self.need(ok,why)
    raise "A03p first Mom: #{why}" unless ok
  end
  def self.protected
    Marshal.dump([$player.party,$player.money,$player.badge_count,$bag,$PokemonGlobal.blue_regions,
      [$PokemonGlobal.pokecenterMapId,$PokemonGlobal.pokecenterX,$PokemonGlobal.pokecenterY,$PokemonGlobal.pokecenterDirection],
      $game_switches,$game_variables,$game_self_switches.instance_variable_get(:@data)])
  end

  def self.assert_native_entries(message,action)
    need(message.owner==Object && message.source_location==[MESSAGES_PATH,405] && !message.super_method,
      "unexpected message owner/site: #{message.owner.inspect} #{message.source_location.inspect}")
    need(action.owner==Game_Player && action.source_location==[HOTFIX_SITE,636] && !action.super_method,
      "unexpected action owner/site: #{action.owner.inspect} #{action.source_location.inspect}")
  end

  def self.verify_loaded_hotfix
    # Python pins the checked-in source before either exe starts and protects it
    # through this run. Check the real compressed PluginManager entry as well.
    hotfix=load_data("Data/PluginScripts.rxdata").select { |row| row[0]==HOTFIX_PLUGIN }
    need(hotfix.length==1 && hotfix[0][1][:version]=="1.0.9","unexpected installed Action hotfix")
    scripts=hotfix[0][2].select { |entry| entry[0].tr("\\","/").split("/").last==HOTFIX_FILE }
    need(scripts.length==1 && scripts[0][0]==HOTFIX_FILE &&
      Zlib::Inflate.inflate(scripts[0][1])==File.binread("Plugins/#{HOTFIX_PLUGIN}/#{HOTFIX_FILE}"),
      "loaded Action hotfix differs from verified source")
  end

  def self.prove(profile,nonce,saves)
    verify_loaded_hotfix
    assert_native_entries(method(:pbMessageDisplay),$game_player.method(:check_event_trigger_there))
    before=protected
    need(INTRO.start(profile,nonce),"could not arm a disposable no-party introduction")
    trace=HOME.walk_to_first_mom(profile)
    need(trace==[29,1,2] && before==protected,"physical route changed protected state")
    need(!INTRO.activate_one(452),"second scene became available before Mom")
    need(!$game_player.check_event_trigger_there([0]) && !pbMapInterpreter.running?,
      "cold Mom page responded before the requested action")
    Input.singleton_class.prepend(UseAtEndOfMessage)
    Object.prepend(ExactMomWindow)
    @gate=DialogueGate.new
    need(INTRO.activate_one(451),"native Mom Action did not complete and restore")
    need(@gate.shown==1 && @gate.used==1,"not precisely one rendered message and one authorized Use")
    @gate=nil
    need(!INTRO.activate_one(451) && !INTRO.activate_one(452) &&
      !$game_player.check_event_trigger_there([0]) && !pbMapInterpreter.running? &&
      HOME::WALK.position==[8027,22,9] && $game_player.direction==8 &&
      !$game_map.events.values.any?(&:starting) && before==protected && Dir.empty?(saves),
      "dialogue replay, next scene, attempted save or persistent state drift")
    if HOME.intro_ids.include?(452)
      return PaldeaA03qClavellBoot.continue_after_mom(profile,nonce,saves,before)
    end
    File.binwrite(File.join(profile,"first-mom-native-ok.txt"),
      [nonce,MARKER,29,1,2,"1 Mom Action","1 Use in exact message","no save or state mutation",
       "#{HOTFIX_SITE}:636","#{MESSAGES_PATH}:641"].join("\n")+"\n")
  ensure
    @gate=nil
  end

  def self.sequential_gate(id)
    need([452,453].include?(id) && HOME.intro_ids.include?(id) && !@gate,"unexpected sequential dialogue")
    @gate=DialogueGate.new(id)
    begin
      yield
      need(@gate.shown==1 && @gate.used==1,"not precisely one dialogue and one authorized Use for #{id}")
    ensure
      @gate=nil
    end
  end

  def self.run
    profile=File.realpath(ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_PROFILE"))
    nonce=ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_NONCE")
    saves=File.realpath(File.join(profile,"saves"))
    need(HOME.intro_ids.include?(451) && ENV["BLUE_PALDEA_A04N_NEMONA_FIGHT_MODE"]=="home" &&
      File.basename(profile).casecmp?("blue-paldea-prologue-action-profile") &&
      File.dirname(saves).casecmp?(profile) && Dir.empty?(saves) && nonce.match?(/\A[0-9a-f]{24}\z/),
      "not an empty hosted Mom renderer")
    index=load_data("Data/MapInfos.rxdata")
    need(index.size==387 && index.fetch(8000).name=="Cabo Poco" &&
      index.fetch(8027).name=="Casa do jogador","wrong owned geometry")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new  # stock scratch initialization only, never a real Paldea owner
    $DEBUG=false
    $game_system.encounter_disabled=true
    before=protected
    $map_factory.setup(8027)
    $game_player.moveto(9,6)
    need(before==protected && $player.party.empty?,"physical inspection seed changed state")
    old_scene=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      prove(profile,nonce,saves)
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
  end
end
