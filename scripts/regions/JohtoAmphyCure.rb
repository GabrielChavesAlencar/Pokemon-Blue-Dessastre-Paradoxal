# J13 card 1 only. Neither old gym compatibility flags nor Steel are set.
module BlueJohtoAmphyCure
  LEDGER = "olivine_amphy_cure_v1".freeze
  ITEM = :SECRETPOTION
  PATIENT = "JH_J12_LIGHTHOUSE_AMPHAROS".freeze

  def self.progress
    return nil unless defined?(BlueJohtoOlivineLighthouse)
    state = BlueJohtoOlivineLighthouse.progress
    state if state.is_a?(Hash)
  end

  def self.context(room)
    return nil unless room.is_a?(Integer) && $game_map && $game_map.map_id == room
    progress
  end

  def self.healed?(state = progress)
    return false unless state.is_a?(Hash)
    record = state[LEDGER]
    record.is_a?(Hash) && record.size == 3 && record["completed"] == true &&
      record["dose"].eql?(1) && ["surf", "fly"].include?(record["return"])
  end

  # Recheck original native receipt after the confirmation menu returns.
  # Neither the old generic flag nor possession of an unrelated bottle suffices.
  def self.return_mode
    return nil unless defined?(BlueJohtoCoastalReturn) && defined?(BlueJohtoCianwoodPharmacy) &&
                      BlueJohtoCianwoodPharmacy.issued? &&
                      BlueJohtoCianwoodPharmacy.carries_prescription?
    return "surf" if BlueJohtoCoastalReturn.physical_returned?
    return "fly" if BlueJohtoCoastalReturn.fly_returned?
    nil
  end

  def self.native_slot(bag)
    return nil unless bag && bag.respond_to?(:pockets) && bag.respond_to?(:quantity) &&
                      bag.respond_to?(:remove) && defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    data = GameData::Item.try_get(ITEM)
    return nil unless data && data.respond_to?(:pocket)
    pockets = bag.pockets
    return nil unless (pockets.is_a?(Hash) || pockets.is_a?(Array)) && !pockets.frozen?
    slot = data.pocket
    return nil unless slot.is_a?(Integer) && slot > 0
    return nil if pockets.is_a?(Array) && slot >= pockets.length
    result = pockets[slot]
    return nil unless result.is_a?(Array) && !result.frozen?
    return nil unless result.all? { |entry| entry.nil? ||
      (entry.is_a?(Array) && entry.size == 2 && entry[0].is_a?(Symbol) &&
       entry[1].is_a?(Integer) && entry[1] > 0) }
    [pockets, slot, result]
  end

  def self.patient_for(room, event_id)
    return nil unless context(room) && event_id.is_a?(Integer) && event_id.positive? &&
                      $game_map.respond_to?(:events)
    patient = $game_map.events[event_id]
    patient if patient && patient.respond_to?(:name) && patient.name == PATIENT &&
      patient.respond_to?(:refresh)
  end
  private_class_method :patient_for

  # No UI, yield, wait, save hook, move route or refresh inside the transaction.
  # Snapshot only the affected native pocket, including order and other items
  # in that pocket. Restoring its array also covers a partial native removal.
  def self.commit(room, amphy_event, expected_patient)
    flags = context(room)
    return false unless flags && !flags.frozen? && !flags.key?(LEDGER) &&
                        expected_patient && patient_for(room, amphy_event).equal?(expected_patient)
    mode = return_mode
    return false unless mode
    bag = $bag
    location = native_slot(bag)
    return false unless location
    pockets, slot, pocket = location
    before = bag.quantity(ITEM)
    return false unless before.is_a?(Integer) && before.positive?
    snapshot = pocket.map { |entry| entry.nil? ? nil : entry.dup }
    expected = {"completed" => true, "dose" => 1, "return" => mode}
    committed = false
    begin
      return false unless bag.remove(ITEM, 1) == true && bag.quantity(ITEM) == before - 1
      return false unless $bag.equal?(bag) && bag.pockets.equal?(pockets) &&
                          pockets[slot].equal?(pocket) && context(room).equal?(flags) &&
                          patient_for(room, amphy_event).equal?(expected_patient)
      original_others = snapshot.compact.reject { |entry| entry[0] == ITEM }
      current_others = pocket.compact.reject { |entry| entry[0] == ITEM }
      return false unless original_others == current_others
      flags[LEDGER] = expected
      return false unless healed?(flags)
      committed = true
    rescue StandardError
      false
    ensure
      unless committed
        pocket.replace(snapshot)
        pockets[slot] = pocket unless pockets[slot].equal?(pocket)
        flags.delete(LEDGER)
      end
    end
  rescue StandardError
    false
  end

  def self.sync_display(room, amphy_event)
    return false unless healed?(context(room)) && $game_self_switches
    patient = patient_for(room, amphy_event)
    return false unless patient
    # This is a rebuildable presentation cache, never the cure ledger. An
    # interrupted display can be retried without spending the medicine again.
    key = [room, amphy_event, "A"]
    return true if $game_self_switches[key] == true
    $game_self_switches[key] = true
    patient.refresh
    true
  rescue StandardError
    $game_self_switches[key] = false if key && $game_self_switches
    false
  end

  def self.jasmine(room, amphy_event)
    flags = context(room)
    patient = patient_for(room, amphy_event)
    return false unless flags && patient
    if healed?(flags)
      sync_display(room, amphy_event)
      pbMessage(_INTL("Jasmine: Amphy já está bem. Obrigada por cuidar dela."))
      return true
    end
    return false if flags.key?(LEDGER) # unknown or malformed cure must not spend a second dose
    unless return_mode
      return BlueJohtoOlivineLighthouse.jasmine(room)
    end
    return false unless pbConfirmMessage(_INTL("Entregar a Poção Secreta a Jasmine para Amphy?"))
    unless context(room).equal?(flags) && commit(room, amphy_event, patient)
      pbMessage(_INTL("A entrega não foi concluída. A Poção Secreta não foi usada."))
      return false
    end
    sync_display(room, amphy_event)
    pbMessage(_INTL("Jasmine dá a dose a Amphy. Amphy se ergue, e a luz da sua cauda volta a brilhar."))
    pbMessage(_INTL("Jasmine: Obrigada! O farol pode voltar a guiar quem estiver no mar."))
    true
  end

  def self.amphy(room, amphy_event)
    flags = context(room)
    return false unless flags
    return BlueJohtoOlivineLighthouse.ampharos(room) unless healed?(flags)
    sync_display(room, amphy_event)
    pbMessage(_INTL("Amphy está alerta. Sua cauda voltou a iluminar a sala."))
    true
  end

  def self.log(room, amphy_event)
    flags = context(room)
    return false unless flags
    return BlueJohtoOlivineLighthouse.log(room) unless healed?(flags)
    sync_display(room, amphy_event)
    pbMessage(_INTL("Diário do farol: Amphy se recuperou. Luz normal restabelecida."))
    true
  end
end
