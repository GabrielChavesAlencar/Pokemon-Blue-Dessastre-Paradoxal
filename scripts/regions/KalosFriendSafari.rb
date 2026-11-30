# Observation only. Does not read contacts, native encounter tables or profiles.
module BlueKalosFriendSafari
  READY = "Data/blue-kalos-friend-safari-preview-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_FRIEND_SAFARI_OBSERVATION_READY_V1".freeze

  def self.visit_allowed?
    return false unless defined?(BlueKalosMaisonSingles) && BlueKalosMaisonSingles.admitted? &&
                        File.file?(READY) && !File.symlink?(READY) && File.size(READY) <= 128
    File.read(READY).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.briefing
    if visit_allowed?
      pbMessage(_INTL("O recinto ao norte é de observação. Não há encontros ou capturas preparados. O retorno à praça está ao sul."))
    else
      blocked
    end
  end

  def self.blocked
    pbMessage(_INTL("O recinto não está aberto. Confira a chegada no terminal. Não usamos códigos de amigos. A saída para a praça está livre."))
    false
  end

  def self.site_notice
    pbMessage(_INTL("Recinto sem encontros. A saída para a recepção está ao sul."))
  end
end
