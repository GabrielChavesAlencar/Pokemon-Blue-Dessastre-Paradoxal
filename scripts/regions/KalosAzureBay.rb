# Uses native Surf and fishing terrain; no cross-region fields or legendary flags.
module BlueKalosAzureBay
  READY_FILE = "Data/blue-kalos-azure-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_AZURE_V1_READY".freeze
  REWARDS = {
    ampharosite: [:AMPHAROSITE, nil, "azure_ampharosite"],
    xscissor: [:TM81, :XSCISSOR, "azure_tm81"],
    scale: [:DEEPSEASCALE, nil, "azure_scale"],
    tooth: [:DEEPSEATOOTH, nil, "azure_tooth"]
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosRoute12Surf)
    BlueKalosRoute12Surf.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.strait
    return unless flags
    pbMessage(_INTL("Baía Azure ao norte. Só dá para atravessar o estreito com Surf."))
  end

  def self.den_sign
    return unless flags
    pbMessage(_INTL("A gruta marinha está fechada. Regresse pelo estreito ao sul."))
  end

  def self.reward(key)
    local = flags
    spec = REWARDS[key]
    return false unless local && spec && ready?
    id, move, claimed = spec
    return false if local[claimed] == true
    item = GameData::Item.try_get(id)
    return false unless item && (!move || (item.respond_to?(:move) && item.move == move))
    return false unless pbReceiveItem(id)
    local[claimed] = true
    true
  end

  def self.ewan
    local = flags
    return false unless local && ready? && local["azure_ewan_won"] != true &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) &&
                        BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        BlueKalosOpening.has_partner? && $game_temp &&
                        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      outcome = TrainerBattle.start_core(:BLUE_KALOS_AZURE_FISHERMAN, "Ewan", 0)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    return false unless outcome == 1 && flags.equal?(local)
    local["azure_ewan_won"] = true
    true
  end
end
