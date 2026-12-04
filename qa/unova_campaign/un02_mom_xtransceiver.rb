module BlueUnovaMomXtransceiver
  DONE = "UNOVA_U07_MOM_XTRANSCEIVER".freeze
  ITEM = :XTRANSCEIVER
  APPROACH = [11,8].freeze
  MESSAGE = "Mãe: Sua jornada começou! Leve o Xtransceiver para mantermos contato.".freeze

  # The donor has no Xtransceiver. Inject only this runtime item into the isolated overlay.
  # Nothing is written to the donor catalog, and no calling feature is installed.
  def self.load_overlay_item!
    raise "Xtransceiver only in the isolated Unova overlay" unless File.file?("Data/blue-mapid-un02-native-config.dat") &&
      ENV["GITHUB_ACTIONS"]=="true" && ENV["GITHUB_REF"]=="refs/heads/qa/mapid-unova-campaign-unified" &&
      ENV["GITHUB_REPOSITORY"]=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
    raise "Stock Xtransceiver must not be overwritten" if GameData::Item.exists?(ITEM)
    pocket=GameData::Item.get(:TOWNMAP).pocket
    GameData::Item.register({id: ITEM, real_name: "Xtransceiver", real_name_plural: "Xtransceivers",
      pocket: pocket, price: 0, field_use: 0, battle_use: 0, consumable: false, flags: ["KeyItem"],
      real_description: "Aparelho de comunicação usado em Unova."})
  end

  def self.play
    return false if @playing || !$bag || !GameData::Item.exists?(ITEM)
    state=BlueUnovaBiancaScene.progress
    return false unless state && state[BlueUnovaFirstCheren::DONE]==true && !state.key?(DONE)
    return false unless $game_map && $game_map.map_id==4001 && $game_player &&
                        [$game_player.x,$game_player.y]==APPROACH && $game_player.direction==8
    quantity=$bag.quantity(ITEM)
    return false unless quantity==1 || (quantity==0 && $bag.can_add?(ITEM,1))
    @playing=true
    begin
      pbMessage(MESSAGE)
      return false unless $bag.quantity(ITEM)==1 || $bag.add(ITEM,1)
      return false unless $bag.quantity(ITEM)==1
      state[DONE]=true
      true
    ensure
      @playing=false
    end
  end
end
