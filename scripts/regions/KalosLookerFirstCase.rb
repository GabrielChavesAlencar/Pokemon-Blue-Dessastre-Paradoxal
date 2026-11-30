# Isolated Looker chapter one. No global calls, gifts or Mega upgrade.
module BlueKalosLookerFirstCase
  READY = "Data/blue-kalos-looker-first-case-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LOOKER_FIRST_CASE_V1_READY".freeze
  CASE_KEY = "kalos_looker_first_case_v1".freeze
  SITES = %w[centro torre ervas hotel museu].freeze

  def self.station_notice
    pbMessage(_INTL("Ao sul fica a viela isolada. Ela não tem passagem para o restante da cidade."))
  end

  def self.ready?
    File.file?(READY) && !File.symlink?(READY) && File.read(READY).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.requirements
    return nil unless ready? && defined?(BlueKalosKiloudeRival) &&
                      defined?(BlueKalosMaisonSingles) && defined?(BlueKalosLeagueHall) &&
                      defined?(BlueKalosAnistarMegaUpgrade) &&
                      BlueKalosAnistarMegaUpgrade.respond_to?(:verified_native_proof)
    progress = BlueKalosKiloudeRival.local
    return nil unless progress && BlueKalosLeagueHall.ready? && BlueKalosLeagueHall.archive(progress)
    participation = BlueKalosMaisonSingles.native_participation_proof(progress)
    roles = BlueKalosKiloudeRival.identity(progress)
    rival = progress[BlueKalosKiloudeRival::RECEIPT]
    return nil unless participation && roles && rival.is_a?(Hash) && rival["schema"] == 1 &&
                      rival["native_decision"] == 1 && rival["name"] == roles[1] &&
                      rival["starter"] == progress["starter"] &&
                      rival["maison_profile"] == participation["profile"] &&
                      BlueKalosKiloudeRival::TOKEN.match?(rival["rival_profile"].to_s)
    # No producer exists in this lot. Future Anistar source must explicitly
    # prove the native upgrade tied to this Hall/rival; a generic ring is not it.
    proof = BlueKalosAnistarMegaUpgrade.verified_native_proof(progress, rival)
    return nil unless proof.is_a?(Hash) && proof["schema"] == 1 &&
                      proof["source"] == "anistar_native_mega_ring_upgrade" &&
                      proof["rival_profile"] == rival["rival_profile"]
    [progress, rival, proof]
  end

  def self.case_record(progress)
    record = progress[CASE_KEY]
    return nil unless record.is_a?(Hash) && record["schema"] == 1 &&
                      %w[open completed].include?(record["status"]) &&
                      record["sites"].is_a?(Array) &&
                      record["sites"].uniq.length == record["sites"].length &&
                      (record["sites"] - SITES).empty? &&
                      (record["status"] != "completed" || record["sites"].sort == SITES.sort)
    record
  end

  def self.locked
    pbMessage(_INTL("A investigação ainda não está disponível. É preciso confirmar o duelo de Kiloude e a melhoria do Mega Ring no relógio de Anistar. A saída fica ao sul."))
    false
  end

  def self.briefing
    context = requirements
    return locked unless context
    progress = context.first
    record = case_record(progress)
    return false if progress.key?(CASE_KEY) && !record
    unless record
      return false unless pbConfirmMessage(_INTL("Looker: Para começar, encontre as cinco marcas de treino nos salões desta viela. Quer aceitar?"))
      return false unless requirements == context && !progress.key?(CASE_KEY)
      progress[CASE_KEY] = {"schema" => 1, "status" => "open", "sites" => []}
      return true
    end
    if record["status"] == "completed"
      pbMessage(_INTL("Looker: O exercício foi concluído. Este escritório ainda não tem outro caso."))
      return false
    end
    if record["sites"].sort != SITES.sort
      pbMessage(_INTL("Looker: Você encontrou {1} das cinco marcas de treino.", record["sites"].length))
      return false
    end
    return false unless requirements == context && case_record(progress).equal?(record)
    record["status"] = "completed"
    pbMessage(_INTL("Looker: Conferi as cinco marcas. O exercício está encerrado."))
    true
  end

  def self.inspect(key)
    context = requirements
    return false unless context
    progress = context.first
    record = case_record(progress)
    label = key.to_s
    return false unless record && record["status"] == "open" &&
                        SITES.include?(label) && !record["sites"].include?(label)
    record["sites"] << label
    pbMessage(_INTL("Você anotou uma marca de treino para Looker."))
    true
  end
end
