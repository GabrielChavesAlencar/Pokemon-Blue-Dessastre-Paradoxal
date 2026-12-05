# Regra do evento autoral da Rota 2, exclusiva da prova isolada BW1.
module BlueUnovaRoute2Shoes
  MAP_ID = 4047
  CUE = [18, 31].freeze
  DONE = "UNOVA_U07_ROUTE2_RUNNING_SHOES".freeze
  GIFT = "Mãe (Xtransceiver): Tenho uma surpresa para a sua viagem: estes tênis deixam você correr!".freeze
  ALREADY = "Mãe (Xtransceiver): Você já pode correr. Aproveite a jornada e não tenha pressa!".freeze

  def self.play
    return false if @playing || !$game_map || $game_map.map_id != MAP_ID
    return false unless $game_player && [$game_player.x, $game_player.y] == CUE
    return false unless $player && $player.respond_to?(:has_running_shoes) &&
                        $player.respond_to?(:has_running_shoes=)
    state = BlueUnovaBiancaScene.progress
    return false unless state && state[BlueUnovaFirstN::DONE] == true &&
                        state[BlueUnovaMomXtransceiver::DONE] == true && !state.key?(DONE)

    @playing = true
    begin
      already = $player.has_running_shoes
      pbMessage(already ? ALREADY : GIFT)
      $player.has_running_shoes = true unless already
      return false unless $player.has_running_shoes
      state[DONE] = true
      true
    ensure
      @playing = false
    end
  end
end
