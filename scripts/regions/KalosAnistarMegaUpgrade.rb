# Isolated Sycamore scene and read-only proof boundary for Looker.
# No producer exists: stock Mega access is not the X/Y sundial upgrade.
module BlueKalosAnistarMegaUpgrade
  READY = "Data/blue-kalos-anistar-mega-consult-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_ANISTAR_MEGA_CONSULT_V1_READY".freeze
  EVENT_ID = 6801
  POSITION = [18, 13].freeze

  def self.ready?
    File.file?(READY) && !File.symlink?(READY) && File.read(READY).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.rival_context(progress, rival)
    return nil unless ready? && defined?(BlueKalosAnistar) && BlueKalosAnistar.open? &&
                      defined?(BlueKalosKiloudeRival) && defined?(BlueKalosMaisonSingles) &&
                      defined?(BlueKalosLeagueHall) && BlueKalosLeagueHall.ready? &&
                      progress && BlueKalosKiloudeRival.local.equal?(progress)
    hall = BlueKalosLeagueHall.archive(progress)
    roles = BlueKalosKiloudeRival.identity(progress)
    maison = BlueKalosMaisonSingles.native_participation_proof(progress)
    portfolio = BlueKalosKiloudeRival.read_profile
    return nil unless hall && roles && maison && portfolio && rival.is_a?(Hash) &&
                      progress[BlueKalosKiloudeRival::RECEIPT].equal?(rival) &&
                      rival["schema"] == 1 && rival["native_decision"] == 1 &&
                      rival["name"] == roles[1] && rival["starter"] == progress["starter"] &&
                      rival["maison_profile"] == maison["profile"] &&
                      rival["rival_profile"] == portfolio.last
    [hall, rival, maison]
  end

  # Interface required by Looker. No bag check, flag synthesis, side effect,
  # speculative vendor method or implicit activation.
  def self.verified_native_proof(progress, rival)
    return nil unless rival_context(progress, rival)
    nil
  end

  def self.at_sundial?(event)
    return false unless $game_map && $game_player && event && event.id == EVENT_ID &&
                        $game_map.events[EVENT_ID].equal?(event) &&
                        [event.x, event.y] == POSITION
    x, y = POSITION
    ($game_player.x - x).abs + ($game_player.y - y).abs == 1
  end

  def self.consult(event)
    return false unless at_sundial?(event)
    progress = BlueKalosKiloudeRival.local if defined?(BlueKalosKiloudeRival)
    rival = progress && progress[BlueKalosKiloudeRival::RECEIPT]
    unless rival_context(progress, rival)
      pbMessage(_INTL("Sycamore: Volte depois de confirmar sua jornada pelo Hall e o duelo em Kiloude. A saída do relógio fica ao norte."))
      return false
    end
    pbMessage(_INTL("Sycamore: Seu duelo em Kiloude está confirmado. Este relógio não pode alterar o Mega Ring nesta edição. Nenhuma melhoria foi registrada."))
    false
  end
end
