# Parked actor probe component; intentionally no entry point, save, warp or gift.

module BlueMapIDGalarLeonMeetingActor
  GRAPHIC = "NPC_SWSH_Leon".freeze
  BLOB = "28c1a7c27da23f9b7ce4a81905e68ec5b6f83401".freeze
  TOKEN = "qa:galar:b01e:leon-contact-only".freeze
  ID = 7001
  EVENT = 1
  AT = [14,12].freeze
  APPROACH = [14,13].freeze

  def self.need(ok, reason)
    raise reason unless ok
  end

  def self.install_scratch_actor(raw)
    profile = File.realpath(ENV.fetch("BLUE_GALAR_LEON_MEETING_PROFILE"))
    saves = File.realpath(File.join(profile,"saves"))
    need(File.basename(profile).casecmp?("blue-mapid-galar-leon-meeting-profile") &&
      File.dirname(saves).casecmp?(profile) && Dir.empty?(saves), "not an empty disposable proof profile")
    sprite = File.binread("Graphics/Characters/#{GRAPHIC}.png")
    original = File.join(profile,"leon-pinned-#{BLOB}.png")
    need(sprite.bytesize > 0 && sprite.bytesize < 200_000 &&
      File.file?(original) && sprite == File.binread(original),
      "sprite does not match the verified Decades Leon bytes")
    need(raw.width == 38 && raw.height == 30 && raw.events.empty? && raw.encounter_list.empty?,
      "actor only is allowed in the sealed authored Wedgehurst terrain")
    e = RPG::Event.new(*AT)
    e.id = EVENT
    e.name = "QA Leon contact only"
    page = e.pages.fetch(0)
    page.graphic.character_name = GRAPHIC
    page.graphic.direction = 2
    page.direction_fix = true
    page.trigger = 0
    page.through = false
    # A native comment lets us observe event dispatch without inventing dialogue,
    # opening service or changing any story variable.
    page.list = [RPG::EventCommand.new(108,0,[TOKEN]),RPG::EventCommand.new(0,0,[])]
    raw.events[EVENT] = e
    raw
  end

  def self.contact
    need($game_map.map_id == ID && [$game_player.x,$game_player.y] == APPROACH &&
      !$DEBUG && !$game_player.through && !$game_temp.player_transferring && !pbMapInterpreter.running?,
      "actor contact was not attempted from the approved native approach")
    actor = $game_map.events.fetch(EVENT)
    need([actor.x,actor.y] == AT && actor.character_name == GRAPHIC &&
      actor.trigger == 0 && !actor.over_trigger? && !actor.starting &&
      actor.list.map(&:code) == [108,0] && actor.list[0].parameters == [TOKEN],
      "wrong actor, layer or event command")
    need(!$game_player.passable?(*APPROACH,8),"actor contact does not block walking")
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && actor.starting,"native Action missed Leon")
    i = pbMapInterpreter
    i.setup_starting_event
    need(i.running? && i.instance_variable_get(:@event_id) == EVENT,"another event received the action")
    deadline = System.uptime + 4
    while i.running? && System.uptime < deadline
      Graphics.update
      Input.update
      i.update
    end
    need(!i.running? && !$game_temp.player_transferring && $game_map.map_id == ID &&
      [$game_player.x,$game_player.y] == APPROACH,"actor did not finish without changing position")
    "galar:wedgehurst:first_leon_meeting"
  end
end
