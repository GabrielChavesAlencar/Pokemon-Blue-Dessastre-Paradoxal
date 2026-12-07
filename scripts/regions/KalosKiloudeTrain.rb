# Optional local TMV. No global connection, no item definition and no fake ticket.
module BlueKalosKiloudeTrain
  READY_FILE = "Data/blue-kalos-kiloude-train-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_KILOUDE_TRAIN_V1_READY".freeze
  NATIVE_PASS = :TMVPASS
  RECEIPT = "kalos_tmv_pass_v1".freeze
  ISSUER = "sycamore_isolated_station".freeze
  ISSUER_MAP_ID = 5048
  ISSUER_EVENT = [6301, "KALOS_TMV_SYCAMORE".freeze, 9, 9].freeze

  def self.progress
    return nil unless defined?(BlueKalosOpening)
    state = BlueKalosOpening.regional_state
    return nil unless state
    flags = state["kalos_opening"]
    flags.is_a?(Hash) ? flags : nil
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE && defined?(BlueKalosLeagueHall) &&
      BlueKalosLeagueHall.ready?
  rescue IOError, SystemCallError
    false
  end

  def self.hall(local)
    BlueKalosLeagueHall.archive(local) if local && ready?
  end

  def self.pass_data
    return nil unless defined?(GameData::Item)
    item = GameData::Item.try_get(NATIVE_PASS)
    return nil unless item && item.id == NATIVE_PASS && item.respond_to?(:is_key_item?) &&
                      item.is_key_item?
    item
  end

  def self.bag_has_pass?
    !!(pass_data && $bag && $bag.has?(NATIVE_PASS))
  end

  def self.receipt?(local)
    record = local[RECEIPT]
    record.is_a?(Hash) && record == {"schema" => 1, "item" => NATIVE_PASS.to_s, "issuer" => ISSUER}
  end

  def self.authorized_ticket?(local)
    !!(hall(local) && receipt?(local) && bag_has_pass?)
  end

  # Source identity: the isolated Lumiose station's reserved map and its
  # existing Sycamore action. Merely owning a Hall record cannot call this
  # grant from a different map or from a replaced event.
  def self.issuer_contact(map, actor, player)
    return nil unless map && $game_map.equal?(map) && map.map_id == ISSUER_MAP_ID &&
                      actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) &&
                      player && $player.equal?(player) && map.events.is_a?(Hash)
    id, name, x, y = ISSUER_EVENT
    event = map.events[id]
    return nil unless event && event.id == id && event.name == name &&
                      event.map_id == ISSUER_MAP_ID && [event.x, event.y] == [x, y] &&
                      actor.pbFacingEvent(true).equal?(event)
    event
  end

  def self.offer_pass
    return false if @issuing_tmv_pass
    local, map, actor, player, bag = progress, $game_map, $game_player, $player, $bag
    event = issuer_contact(map, actor, player)
    return false unless event
    archive = hall(local)
    unless archive
      pbMessage(_INTL("Sycamore: Registre sua equipe vencedora no Hall antes de pedir o passe."))
      return false
    end
    item = pass_data
    unless item && bag
      pbMessage(_INTL("O passe TMV nativo ainda não está disponível nesta base."))
      return false
    end
    if local.key?(RECEIPT) || bag_has_pass?
      if authorized_ticket?(local)
        pbMessage(_INTL("Sycamore: Seu passe está em ordem. O embarque fica na plataforma."))
      else
        pbMessage(_INTL("O passe e o registro local não conferem. A estação não emite outra cópia."))
      end
      return false
    end

    same_context = lambda do
      progress.equal?(local) && hall(local).equal?(archive) &&
        issuer_contact(map, actor, player).equal?(event) &&
        $bag.equal?(bag) && pass_data.equal?(item) && !local.key?(RECEIPT)
    end
    @issuing_tmv_pass = true
    begin
      return false unless pbConfirmMessage(_INTL("Sycamore: Quer receber seu passe TMV para visitar Kiloude?"))
      return false unless same_context.call && !bag_has_pass?
      return false unless pbReceiveItem(NATIVE_PASS)
      # A context change during the native item dialogue is not a confirmed
      # issuance. Keep the existing mismatch gate; never emit a second copy.
      return false unless same_context.call && bag_has_pass?
      local[RECEIPT] = {"schema" => 1, "item" => NATIVE_PASS.to_s, "issuer" => ISSUER}
      true
    ensure
      @issuing_tmv_pass = false
    end
  end

  def self.board_confirm?
    local = progress
    return false unless authorized_ticket?(local)
    archive = hall(local)
    return false unless pbConfirmMessage(_INTL("Embarcar no TMV para Kiloude?"))
    progress.equal?(local) && hall(local).equal?(archive) && authorized_ticket?(local)
  end

  def self.board_blocked
    return if authorized_ticket?(progress) # Cancelled, not a missing ticket.
    pbMessage(_INTL("O embarque para Kiloude exige o registro do Hall e o passe TMV emitido na estação."))
  end

  def self.station_notice
    pbMessage(_INTL("Balcão do passe à esquerda, plataforma ao norte. A saída para a avenida ainda não faz parte deste trecho."))
  end

  def self.return_notice
    pbMessage(_INTL("A saída para Kiloude fica ao sul. A plataforma de volta para a estação de Lumiose fica ao norte."))
  end

  def self.city_notice
    pbMessage(_INTL("Praça de Kiloude. O terminal ao sul mantém o retorno livre, mesmo sem o passe."))
  end

  def self.north_notice
    pbMessage(_INTL("O acesso ao Battle Maison ainda não está disponível. Volte pela praça para tomar o trem."))
  end
end
