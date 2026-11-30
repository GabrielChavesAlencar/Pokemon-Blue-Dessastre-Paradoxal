# Detached Route 14 story; not loaded by existing Kalos bundles.
module BlueKalosR14ScaryHouse
  HOST = "KALOS_R14_SCARY_HOST".freeze
  STORY = "r14_scary_house_story".freeze
  TIPS = [100, 500, 1000].freeze
  READY_FILE = "Data/blue-kalos-r14-scary-house-ready.txt".freeze
  READY_MARK = "BLUE_KALOS_R14_SCARY_HOUSE_V1_READY".freeze

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_MARK
  rescue IOError, SystemCallError
    false
  end

  def self.flags
    BlueKalosLaverreTrail.flags if defined?(BlueKalosLaverreTrail)
  end

  def self.open?
    local = flags
    return false unless local && ready? && BlueKalosLaverreTrail.route_open?
    rival = BlueKalosLaverreTrail.rival_profile(local, $player)
    !!(rival && local[BlueKalosLaverreTrail::RIVAL_RECEIPT] == "#{rival[1]}:#{rival[2]}")
  end

  def self.closed
    return unless flags
    pbMessage(_INTL("Shauna: Vamos dar uma olhada no casarão depois da sua revanche na entrada da trilha."))
  end

  def self.host_contact?(local, map, actor, player)
    return false unless local && flags.equal?(local) && open? &&
                        $player.equal?(player) && map && $game_map.equal?(map) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) &&
                        map.respond_to?(:events)
    events = map.events
    return false unless events.is_a?(Hash)
    candidates = events.values.select { |event| event && event.name == HOST }
    return false unless candidates.length == 1
    host = candidates.first
    !!(events[host.id].equal?(host) && host.map_id == map.map_id && [host.x, host.y] == [8, 4] &&
       actor.pbFacingEvent(true).equal?(host))
  end

  def self.optional_tip(local, map, actor, player, receipt)
    return false unless player.respond_to?(:money) && player.respond_to?(:money=)
    choices = TIPS.map { |amount| _INTL("Deixar {1}", amount) } << _INTL("Não deixar gorjeta")
    picked = pbMessage(_INTL("Contador: Quer deixar uma gorjeta pela história?"), choices, -1)
    return false unless picked.is_a?(Integer) && picked.between?(0, TIPS.length - 1)
    amount = TIPS.fetch(picked)
    return false unless pbConfirmMessage(_INTL("Entregar {1} em dinheiro do jogo?", amount))
    return false unless host_contact?(local, map, actor, player) && local[STORY].equal?(receipt) &&
                        !receipt.key?("tip")
    money = player.money
    unless money.is_a?(Integer) && money >= amount
      pbMessage(_INTL("Você não tem esse valor. A história continua gratuita."))
      return false
    end
    player.money = money - amount
    return false unless player.money == money - amount
    receipt["tip"] = amount
    true
  end

  def self.host
    return false if @telling
    local, map, actor, player = flags, $game_map, $game_player, $player
    return false unless host_contact?(local, map, actor, player) && player
    if local.key?(STORY)
      pbMessage(_INTL("Contador: A história acabou. A saída fica atrás de você, para a trilha."))
      return false
    end
    @telling = true
    begin
      pbMessage(_INTL("Shauna: Então era aqui que começava o boato. Vamos ouvir o que ele tem a dizer."))
      pbMessage(_INTL("Contador: Numa noite de chuva, contei passos no corredor. Quando acendi a luz, só havia marcas no teto."))
      pbMessage(_INTL("Contador: Desde então, antes de fechar esta porta, conto meus próprios passos. Às vezes são um a mais."))
      return false unless host_contact?(local, map, actor, player) && !local.key?(STORY)
      receipt = {"heard" => true}
      local[STORY] = receipt
      optional_tip(local, map, actor, player, receipt)
      pbMessage(_INTL("Shauna: Já ouvi o bastante! Vamos voltar à trilha e seguir para Laverre."))
    ensure
      @telling = false
    end
    true
  end
end
