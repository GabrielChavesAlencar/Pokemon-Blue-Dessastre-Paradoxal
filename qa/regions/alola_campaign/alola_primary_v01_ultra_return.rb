# frozen_string_literal: true
require_relative "alola_primary_v01_ultra_necrozma"
module BlueAlolaV01UltraReturn
  B=BlueAlolaV01UltraNecrozma
  U=B::T::U
  T=U::T
  FIELD=:@blue_alola_v01_ultra_return
  BEAST=:BEASTBALL
  ALLOWED=[:poipole,:returned,:rewarded].freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def available?; B.won?; end
    def state
      return unless available?
      entries=$PokemonGlobal.instance_variable_get(FIELD) || []
      entries if entries.is_a?(Array) && entries.uniq==entries && (entries-ALLOWED).empty? &&
        (!entries.include?(:rewarded) || entries.include?(:returned))
    end
    def passed?(tag); state && state.include?(tag); end
    def returned?; passed?(:returned); end
    def rewarded?; passed?(:rewarded); end
    def record(tag)
      entries=state
      raise "Invalid Ultra expedition update" unless entries && !entries.include?(tag) && ALLOWED.include?(tag)
      $PokemonGlobal.instance_variable_set(FIELD,entries+[tag])
    end
    def poipole
      @outcome=:blocked
      return unless state && U.owns?(:host)
      donor=T.solar? ? "Phyco" : "Zossie"
      return @outcome=:already_received if passed?(:poipole)
      return @outcome=:missing_catalog unless GameData::Species.exists?(:POIPOLE)
      say("#{donor}: A luz voltou. Quero que leve um Poipole com você.")
      return @outcome=:declined unless ask("Aceitar Poipole?")
      return @outcome=:full unless pbAddPokemon(:POIPOLE,40)
      record(:poipole)
      @outcome=:received
    end
    def can_return?
      state && U.owns?(:companion) && File.file?("Data/Map6080.rxdata") &&
        !$PokemonGlobal.surfing && !$game_temp.in_battle && !$game_temp.player_transferring && $scene.is_a?(Scene_Map)
    end
    def return_altar
      @outcome=:blocked
      return unless can_return?
      return @outcome=:declined unless ask("Voltar ao altar em Alola?")
      return unless can_return?
      U::F.transfer(6080,30,11,8)
      record(:returned) unless returned?
      @outcome=:returned
    end
    def revisit
      @outcome=:blocked
      return unless returned? && U.can_board?
      return @outcome=:declined unless ask("Voltar à Ultra Megalópolis?")
      choice=pbMessage("Em quem você quer montar?",["Solgaleo","Lunala","Cancelar"],3)
      return @outcome=:declined unless [0,1].include?(choice) && U.can_board?
      result,mid=U.ride_screen(choice==0 ? "Solgaleo" : "Lunala")
      return @outcome=result unless result==:arrived && mid==6092 && U.can_board?
      U::F.transfer(6092,26,41,8)
      @outcome=:revisited
    end
    def reward
      @outcome=:blocked
      return unless returned? && T.owns?(:lusamine)
      return @outcome=:already_rewarded if rewarded?
      return @outcome=:missing_catalog unless GameData::Item.exists?(BEAST)
      unless $bag.can_add?(BEAST,3) && pbReceiveItem(BEAST,3)
        say("Lusamine: Libere espaço para três Beast Balls; vou guardá-las para você.")
        return @outcome=:bag_full
      end
      record(:rewarded)
      say("Lusamine: Lillie e eu vamos levar Nebby ao Paraíso Aether para que ele receba tratamento.")
      pbFadeOutIn do
        $game_self_switches[[6080,2,"A"]]=true
        $game_map.refresh
      end
      @outcome=:rewarded
    end
  end
end
