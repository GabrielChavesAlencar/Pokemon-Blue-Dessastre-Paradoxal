# frozen_string_literal: true
require_relative "alola_primary_v01_hauoli_cemetery"
require_relative "alola_primary_v01_lush_corridor"
module BlueAlolaV01LushPetals
  C=BlueAlolaV01HauoliCemetery; T=C::T; G=BlueAlolaV01LushCorridor
  TYPES={mallow:[:ALOLA_V01_MALLOW_QA,"Mallow"],lana:[:ALOLA_V01_LANA_QA,"Lana"]}.freeze
  TEAM={
    mallow:[
      [:TREVENANT,0,51,1,:NATURALCURE,[:HORNLEECH,:SHADOWCLAW,:LEECHSEED],nil],
      [:SHIINOTIC,0,51,1,:EFFECTSPORE,[:MOONBLAST,:GIGADRAIN,:SPORE],nil],
      [:TSAREENA,0,51,1,:LEAFGUARD,[:TROPKICK,:LOWSWEEP,:UTURN],:GRASSIUMZ],
    ],
    lana:[
      [:LANTURN,0,51,1,:VOLTABSORB,[:DISCHARGE,:HYDROPUMP,:THUNDERWAVE],nil],
      [:CLOYSTER,0,51,1,:SKILLLINK,[:SPIKECANNON,:ICICLECRASH,:SPIKES],nil],
      [:ARAQUANID,0,51,1,:WATERBUBBLE,[:LIQUIDATION,:LEECHLIFE,:CRUNCH],:WATERIUMZ],
    ],
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def accept_trip?; pbConfirmMessage("Seguir com Ilima até a entrada de Lush Jungle?"); end
    def active?; T.done?(:orange) && File.file?("Data/Map6048.rxdata"); end
    def reveal; $game_self_switches[[6048,17,"B"]]=active? == true; end
    def from_ilima
      return :already_received unless active? && !T.done?(:blue_green) && C.actor?(:ilima)
      return :already_received unless accept_trip? && C.actor?(:ilima) && !$game_temp.player_transferring
      reveal
      T::H::R::U::F.transfer(6048,16,50,8)
      :to_lush
    end
    def owns?(k)
      return G.owns?(:mallow) if k==:mallow
      e=T::X.actor(6048,[72,52],17,[15,49],[15,50],8,"Alola V01: Lana na trilha das pétalas")
      e && e.character_name=="AlolaV01MomKanto" &&
        T::L.exact_commands?(e.list,[355,0],[["BlueAlolaV01LushPetals.lana"],[]])
    end
    def mallow; meet(:mallow); end
    def lana; meet(:lana); end
    def meet(k)
      @outcome=:blocked
      return unless active? && owns?(k)
      return @outcome=:already_received if T.done?(:blue_green)
      challenger=T::H::R::T.solar? ? :mallow : :lana
      if T.next_step==:won_lush
        if k!=challenger
          say("#{TYPES[k][1]}: Fale primeiro com #{TYPES[challenger][1]}.")
          return @outcome=:wrong_captain
        end
        type,name=TYPES.fetch(k)
        source=T.build_trainer(name,type,1,120,TEAM.fetch(k))
        result=T.trainer_battle(k,source,owner:proc { owns?(k) && T.next_step==:won_lush })
        return @outcome=result unless result==:won
        T.step(:won_lush)
      end
      return unless T.next_step==:blue_green && T.prepare_catalog!
      kind=k==:mallow ? :green : :blue
      item=T::PETALS.fetch(kind)[0]
      already=$bag.has?(item)
      return @outcome=:bag_full unless already || ($bag.can_add?(item,1) && pbReceiveItem(item,1))
      if [:blue,:green].all? { |petal| $bag.has?(T::PETALS.fetch(petal)[0]) }
        T.step(:blue_green)
        say("Mallow: Agora procure Kiawe no Wela Volcano Park.")
        return @outcome=:both_petals
      end
      @outcome=already ? :other_captain : kind
    end
  end
end
