# frozen_string_literal: true
require_relative "alola_primary_v01_mina_trial"
module BlueNPC_USUM_HauoliCemetery
  T=BlueAlolaV01MinaTrial
  H=BlueAlolaV01Route2Beach
  X=T::X; L=T::L
  PORTS={
    into_cemetery:[6011,[40,36],31,[23,28],[22,28],6,"Rota 2 para Cemitério de Hau’oli",[0,6033,2,22,6,0]],
    into_route2:[6033,[34,28],1,[1,22],[2,22],4,"Cemitério de Hau’oli para Rota 2",[0,6011,22,28,4,0]],
  }.freeze
  ACTORS={
    ilima:[2,[18,5],[18,6],"Ilima no cemitério","AlolaV01KukuiKanto"],
    hau:[3,[3,21],[3,22],"Hau no cemitério depois de Mina","NPC_USUM_Hau"],
  }.freeze
  TYPE=:ALOLA_V01_ILIMA_QA
  TEAM=[
    [:GUMSHOOS,0,51,0,:STAKEOUT,[:CRUNCH,:HYPERFANG,:SUPERFANG],nil],
    [:SMEARGLE,0,51,0,:TECHNICIAN,[:EXTREMESPEED,:FLAMETHROWER,:SURF,:ENERGYBALL],nil],
    [:KOMALA,0,51,0,:COMATOSE,[:SUCKERPUNCH,:WOODHAMMER,:SLAM],:NORMALIUMZ],
  ].freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def cross?(key)
      return false unless !$PokemonGlobal.surfing && File.file?("Data/Map6033.rxdata")
      *args,label,dest=PORTS.fetch(key)
      e=X.actor(*args,"Alola V01: "+label)
      return false unless e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueNPC_USUM_HauoliCemetery.cross?(:#{key})"],dest,[],[]])
      if key==:into_cemetery
        late=T.done?(:pink)==true
        [2,3].each { |id| $game_self_switches[[6033,id,"B"]]=late }
      end
      true
    end
    def actor?(key)
      i,xy,xy2,label,art=ACTORS.fetch(key)
      e=X.actor(6033,[34,28],i,xy,xy2,8,"Alola V01: "+label)
      e && e.character_name==art && L.exact_commands?(e.list,[355,0],[["BlueNPC_USUM_HauoliCemetery.#{key}"],[]])
    end
    def hau
      @outcome=:blocked
      return unless T.done?(:pink) && actor?(:hau)
      return @outcome=:already_gift if $game_self_switches[[6033,3,"A"]]
      return @outcome=:missing_catalog unless GameData::Item.exists?(:MAXELIXIR)
      return @outcome=:bag_full unless $bag.can_add?(:MAXELIXIR,1) && pbReceiveItem(:MAXELIXIR,1)
      $game_self_switches[[6033,3,"A"]]=true
      @outcome=:max_elixir
    end
    def ilima
      @outcome=:blocked
      return unless T.done?(:pink) && actor?(:ilima)
      if T.done?(:orange)
        return @outcome=BlueAlolaV01LushPetals.from_ilima if defined?(BlueAlolaV01LushPetals)
        return @outcome=:already_received
      end
      if T.next_step==:won_ilima
        trainer=T.build_trainer("Ilima",TYPE,0,120,TEAM)
        result=T.trainer_battle(:ilima_petal,trainer,owner:proc { actor?(:ilima) && T.next_step==:won_ilima })
        return @outcome=result unless result==:won
        T.step(:won_ilima)
      end
      @outcome=T.petal(:orange)
      say("Ilima: Leve a Pétala Laranja. Encontre Lana e Mallow em Lush Jungle.") if @outcome==:received
      @outcome
    end
  end
end
