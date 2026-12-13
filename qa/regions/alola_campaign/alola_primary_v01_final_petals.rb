# frozen_string_literal: true
require_relative "alola_primary_v01_wela_petals"
require_relative "alola_primary_v01_hokulani_observatory"
require_relative "alola_primary_v01_aether_house"
module BlueAlolaV01FinalPetals
  T=BlueAlolaV01MinaTrial
  O=BlueAlolaV01HokulaniObservatory
  N=BlueAlolaV01AetherHouse
  NPC={
    guzma:[6067,[50,42],18,[33,17],[33,18],"Guzma na volta à Aether House","AlolaV01SkullGrunt"],
    hau:[6067,[50,42],19,[34,17],[34,18],"Hau na volta à Aether House","NPC_USUM_Hau"],
    nanu:[6103,[26,35],18,[16,9],[16,10],"Nanu no salão da Aether House","NPC_USUM_Nanu"],
  }.freeze
  TEAMS={
    sophocles:[
      [:TOGEDEMARU,0,51,1,:IRONBARBS,[:SPIKYSHIELD,:ZINGZAP,:FELLSTINGER],nil],
      [:MAGNEZONE,0,51,2,:STURDY,[:FLASHCANNON,:DISCHARGE,:TRIATTACK],nil],
      [:GOLEM,1,51,0,:STURDY,[:STONEEDGE,:THUNDERPUNCH,:STEAMROLLER],:ELECTRIUMZ],
    ],
    nanu:[
      [:SABLEYE,0,52,1,:KEENEYE,[:POWERGEM,:SHADOWBALL,:DARKPULSE],nil],
      [:ABSOL,0,52,0,:SUPERLUCK,[:NIGHTSLASH,:PSYCHOCUT,:SUCKERPUNCH],nil],
      [:PERSIAN,1,53,1,:FURCOAT,[:POWERGEM,:FAKEOUT,:DARKPULSE],:DARKINIUMZ],
    ],
  }.freeze
  INFO={sophocles:["Sophocles",:ALOLA_V01_SOPHOCLES_PETAL_QA,0,120],
        nanu:["Nanu",:ALOLAN_USUM_NANU,0,160]}.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def yellow_ready?; T.done?(:red); end
    def purple_ready?; T.done?(:yellow); end
    def reveal
      show=purple_ready? == true
      NPC.each_value { |mid,_,id,*_| $game_self_switches[[mid,id,"B"]]=show }
    end
    def owns?(k)
      return O.owns?(:sophocles) if k==:sophocles
      *args,label,sprite=NPC.fetch(k)
      e=T::X.actor(*args,8,"Alola V01: "+label)
      e && e.character_name==sprite &&
        T::L.exact_commands?(e.list,[355,0],[["BlueAlolaV01FinalPetals.#{k}"],[]])
    end
    def solar?; T::H::R::T.solar?; end
    def captain(k,phase,item,battle)
      return :already_received if T.done?(item)
      if T.next_step==phase
        if battle
          t=T.build_trainer(*INFO.fetch(k),TEAMS.fetch(k))
          d=T.trainer_battle(k,t,owner:proc { owns?(k) && T.next_step==phase })
          return d unless d==:won
        end
        T.step(phase)
      end
      T.petal(item)
    end
    def sophocles
      return @outcome=:blocked unless yellow_ready? && owns?(:sophocles)
      @outcome=captain(:sophocles,:sophocles_done,:yellow,solar?)
      say("Sophocles: Agora vá à Aether House buscar a Pétala Roxa.") if @outcome==:received
      @outcome
    end
    def nanu
      return @outcome=:blocked unless purple_ready? && owns?(:nanu)
      @outcome=captain(:nanu,:nanu_done,:purple,!solar?)
      say("Nanu: Acerola não está. Leve a Pétala Roxa e volte à casa-barco de Mina.") if @outcome==:received
      @outcome
    end
    def guzma
      return @outcome=:blocked unless purple_ready? && owns?(:guzma)
      return @outcome=:already_gift if $game_self_switches[[6067,18,"A"]]
      return @outcome=:missing_catalog unless GameData::Item.exists?(:GRIPCLAW)
      return @outcome=:bag_full unless $bag.can_add?(:GRIPCLAW,1) && pbReceiveItem(:GRIPCLAW,1)
      $game_self_switches[[6067,18,"A"]]=true
      @outcome=:grip_claw
    end
    def hau
      say("Hau: Guzma ficou aqui. Nanu está lá dentro no lugar de Acerola.") if purple_ready? && owns?(:hau)
    end
  end
end
