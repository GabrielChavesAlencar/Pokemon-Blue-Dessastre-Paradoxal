# This module reports existing progress, never writes story or award state.
module BlueKalosFlareEgress
  READY_FILE = "Data/blue-kalos-flare-hq-egress-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_FLARE_HQ_SERVICE_EGRESS_V1_READY".freeze

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.reentry_open?
    !!(ready? && defined?(BlueKalosFlareHQ) && BlueKalosFlareHQ.perimeter_clear?)
  end

  def self.reentry_blocked
    pbMessage(_INTL("A escotilha abre para quem está saindo. Para entrar agora, use a portaria do quartel."))
  end

  def self.town_post
    if reentry_open?
      pbMessage(_INTL("A escada de serviço retorna ao perímetro. A portaria continua junto aos menires."))
    else
      pbMessage(_INTL("A escada de serviço está fechada pelo lado de fora."))
    end
  end

  def self.perimeter_post
    pbMessage(_INTL("Saída de serviço para Geosenge ao leste. A porta abre para sair, mesmo com os guardas no perímetro."))
    if reentry_open?
      pbMessage(_INTL("As duas vigias do perímetro foram vencidas. A ala mais profunda permanece lacrada."))
    end
  end

  def self.service_post
    pbMessage(_INTL("Suba ao norte para Geosenge. A porta sul volta ao perímetro quando a reentrada está liberada."))
  end
end
