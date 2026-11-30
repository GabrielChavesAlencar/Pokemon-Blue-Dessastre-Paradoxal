# One post-Glacier story handoff. It never edits Goldenrod, Ilex or phone
# contacts, moves the player, fights, grants an item, or mounts a Radio arc.
module BlueJohtoElmRelay
  KEY = "mahogany_elm_broadcast_notice_v1".freeze
  STARTED = "goldenrod_radio_takeover_started".freeze
  CONTACT_NAMES = ["Elm", "Professor Elm", "Prof. Elm"].freeze
  CHANNELS = ["pending", "phone", "local"].freeze

  def self.register(room, event_id, contact = nil)
    return false unless room.is_a?(Integer) && (1..999).cover?(room) && !(600..699).cover?(room) &&
                        event_id.is_a?(Integer) && event_id.positive? &&
                        defined?(pbRgssExists?) && pbRgssExists?(format("Data/Map%03d.rxdata", room))
    if contact
      return false unless contact.is_a?(Array) && contact.size == 2
      lab, name = contact
      return false unless lab.is_a?(Integer) && (1..999).cover?(lab) && lab != room &&
                          CONTACT_NAMES.include?(name) && pbRgssExists?(format("Data/Map%03d.rxdata", lab))
      contact = [lab, name.dup.freeze].freeze
    end
    reviewed = [room, event_id, contact].freeze
    return @binding == reviewed if @binding
    @binding = reviewed
    true
  end

  def self.authority(room, win)
    return nil unless @binding && room == @binding[0] && defined?(BlueJohtoPryce) &&
                      BlueJohtoPryce.in_gym?(room) && BlueJohtoPryce.hq_done? &&
                      BlueJohtoPryce.earned?("GLACIER") && win.is_a?(Hash) && win["won"] == true &&
                      BlueJohtoPryce.progress.equal?(win) && defined?(BlueJohtoMahogany)
    native = BlueJohtoPryce.find_actor(room, "PRYCE")
    return nil unless native && native.respond_to?(:id) && native.id == @binding[1]
    flags = BlueJohtoPilot.progress
    flags if flags.is_a?(Hash)
  end

  # Commit the compatible regional request before dialog, but do not forge
  # it if the legacy hook rejects the route. No TM/HM state is read here.
  def self.prepare_from_pryce(room, win)
    flags = authority(room, win)
    return false unless flags && !flags.frozen?
    if flags.key?(KEY)
      return flags[STARTED] == true && CHANNELS.include?(flags[KEY])
    end
    # A save that already started the legacy arc must not receive a duplicate call.
    return false if flags[STARTED] == true
    return false if flags.key?(STARTED) && flags[STARTED] != false
    return false unless BlueJohtoMahogany.respond_to?(:radio_takeover) &&
                        BlueJohtoMahogany.progress.equal?(flags)
    had_old = flags.key?(STARTED)
    committed = false
    begin
      return false unless BlueJohtoMahogany.radio_takeover == true && flags[STARTED] == true
      flags[KEY] = "pending"
      committed = true
    ensure
      unless committed
        flags.delete(KEY)
        if had_old
          flags[STARTED] = false
        else
          flags.delete(STARTED)
        end
      end
    end
  rescue StandardError
    false
  end

  def self.native_elm_contact
    return nil unless @binding && @binding[2] && $player &&
                      $player.respond_to?(:has_pokegear) && $player.has_pokegear &&
                      $PokemonGlobal && $PokemonGlobal.respond_to?(:phone) &&
                      defined?(Phone::Contact) && defined?(Phone::Call) &&
                      Phone::Call.respond_to?(:can_make?) && Phone::Call.respond_to?(:play) &&
                      Phone::Call.method(:play).arity == 2 && Phone::Call.can_make?
    lab, name = @binding[2]
    phone = $PokemonGlobal.phone
    return nil unless phone && phone.respond_to?(:get)
    contact = phone.get(false, name)
    return nil unless contact.is_a?(Phone::Contact) && contact.respond_to?(:trainer?) && !contact.trainer? &&
                      contact.respond_to?(:visible?) && contact.visible? &&
                      contact.respond_to?(:map_id) && contact.map_id == lab &&
                      contact.respond_to?(:name) && contact.name == name
    contact
  rescue StandardError
    nil
  end

  def self.story_text
    _INTL("Elm: A transmissão da Torre de Rádio de Goldenrod mudou de repente. Vá até a torre e descubra o que aconteceu. Siga pelo caminho de sempre.")
  end

  def self.local_note
    pbMessage(_INTL("Pryce: Elm deixou um recado. A transmissão de Goldenrod mudou de repente. Investigue a Torre de Rádio quando chegar à cidade."))
  end

  def self.deliver_from_pryce(room, win)
    flags = authority(room, win)
    return false unless flags && !flags.frozen? && flags[STARTED] == true && flags[KEY] == "pending"
    contact = native_elm_contact
    unless contact
      flags[KEY] = "local"
      local_note
      return true
    end
    # Write the single attempt before the native call's message loop can
    # re-enter or yield. If native presentation fails, never dial again.
    flags[KEY] = "phone"
    begin
      Phone::Call.play(story_text, contact)
    rescue StandardError
      flags[KEY] = "local"
      pbMessage(_INTL("Pryce: Se a ligação caiu, o recado era este: investigue a Torre de Rádio em Goldenrod."))
    end
    true
  end

  # Goldenrod can read the durable handed-off notice, never pending or
  # an isolated legacy start flag. Reading does not create an entry.
  def self.handoff_delivered?
    return false unless @binding && defined?(BlueJohtoPryce) && BlueJohtoPryce.hq_done? &&
                        BlueJohtoPryce.earned?("GLACIER")
    win = BlueJohtoPryce.progress
    local = BlueJohtoPilot.progress
    !!(win.is_a?(Hash) && win["won"] == true && local.is_a?(Hash) &&
       local[STARTED] == true && ["local", "phone"].include?(local[KEY]))
  end

  def self.reminder?(room, win)
    flags = authority(room, win)
    !!(flags && flags[STARTED] == true && ["local", "phone"].include?(flags[KEY]))
  end
end
