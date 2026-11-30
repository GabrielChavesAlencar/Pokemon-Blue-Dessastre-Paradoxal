# Optional local TMV. No global connection, no item definition and no fake ticket.
module BlueKalosKiloudeTrain
  READY_FILE = "Data/blue-kalos-kiloude-train-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_KILOUDE_TRAIN_V1_READY".freeze
  NATIVE_PASS = :TMVPASS
  RECEIPT = "kalos_tmv_pass_v1".freeze
  ISSUER = "sycamore_isolated_station".freeze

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

  def self.offer_pass
    local = progress
    archive = hall(local)
    unless archive
      pbMessage(_INTL("Sycamore: Registre sua equipe vencedora no Hall antes de pedir o passe."))
      return false
    end
    unless pass_data && $bag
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
    return false unless pbConfirmMessage(_INTL("Sycamore: Quer receber seu passe TMV para visitar Kiloude?"))
    return false unless progress.equal?(local) && hall(local).equal?(archive) &&
                        pass_data && $bag && !local.key?(RECEIPT) && !bag_has_pass?
    return false unless pbReceiveItem(NATIVE_PASS)
    return false unless progress.equal?(local) && hall(local).equal?(archive) &&
                        bag_has_pass? && !local.key?(RECEIPT)
    local[RECEIPT] = {"schema" => 1, "item" => NATIVE_PASS.to_s, "issuer" => ISSUER}
    true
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
