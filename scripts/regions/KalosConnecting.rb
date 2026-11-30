# Source-only optional Château and southern Connecting Cave episode.
# No global hooks, ranks, trainer shortcuts, or save migrations.
module BlueKalosConnecting
  READY_FILE = "Data/blue-kalos-connecting-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_CONNECTING_V1_READY".freeze
  TRAINERS = {
    Camille: :BLUE_KALOS_CHATEAU_WOMAN,
    Estelle: :BLUE_KALOS_CHATEAU_WOMAN,
    Evran: :BLUE_KALOS_CHATEAU_MAN
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosRouteSeven) && BlueKalosRouteSeven.bridge_open?
    BlueKalosRouteSeven.flags
  end

  def self.ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.west_sign
    return unless flags
    pbMessage(_INTL("O Château fica ao norte da estrada. Depois dele, a passagem sul da caverna leva à Rota 8."))
    true
  end

  def self.reception
    local = flags
    return false unless local
    book = local["chateau_opening_wins"]
    return false unless book.nil? || book.is_a?(Hash)
    victories = TRAINERS.keys.count { |name| book && book[name.to_s] == true }
    unless local["chateau_registered"] == true
      pbMessage(_INTL("Hennessy: Pela recomendação de Viola, você pode disputar as primeiras batalhas do Château."))
      local["chateau_registered"] = true
    end
    pbMessage(_INTL("Vitórias registradas nesta primeira sala: {1} de {2}.", victories, TRAINERS.length))
    pbMessage(_INTL("Hennessy: Esta recepção atende apenas a primeira sala. Títulos e decretos não estão disponíveis aqui. Para voltar à Rota 7, use a porta ao sul."))
    true
  end

  def self.challenger(key)
    local = flags
    return false unless local && TRAINERS.key?(key)
    unless local["chateau_registered"] == true
      pbMessage(_INTL("Antes de batalhar, apresente-se a Hennessy no salão."))
      return false
    end
    book = local["chateau_opening_wins"]
    return false unless book.nil? || book.is_a?(Hash)
    if book && book[key.to_s] == true
      pbMessage(_INTL("Nossa primeira disputa já está registrada."))
      return false
    end
    return false unless ready? && BlueKalosOpening.has_partner? &&
                        defined?(BattleCreationHelperMethods) &&
                        !BattleCreationHelperMethods.skip_battle?
    return false unless TrainerBattle.start(TRAINERS.fetch(key), key.to_s, 0) == true
    local["chateau_opening_wins"] ||= {}
    local["chateau_opening_wins"][key.to_s] = true
    true
  end

  def self.scientist
    return false unless flags && defined?($player) && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Cientista: Quer descansar seus Pokémon antes de continuar?"))
    $player.heal_party
    # This is not a Pokémon Center; keep the existing respawn checkpoint.
    pbMessage(_INTL("Cientista: Pronto! O túnel sul leva à parte alta da Rota 8."))
    true
  end

  def self.cliff_sign
    return unless flags
    pbMessage(_INTL("A saída da caverna leva de volta à Rota 7. A trilha costeira adiante ainda está fechada."))
    true
  end
end
