# frozen_string_literal: true
require_relative "alola_primary_v01_hapu_grand_trial"
module BlueAlolaV01Lanakila
  H=BlueAlolaV01HapuGrandTrial; T=H::T; X=T::X; L=T::L
  FIELD=:@blue_alola_v01_lanakila_gladion
  PORTS={
    into_base:[6007,[78,42],18,[53,0],[53,1],8,"Tapu Village para base de Lanakila",[0,6112,12,41,8,0]],
    into_tapu:[6112,[26,43],1,[12,42],[12,41],2,"Base de Lanakila para Tapu Village",[0,6007,53,1,2,0]],
    into_ice:[6112,[26,43],2,[16,7],[16,8],8,"Patamar para primeira caverna de Lanakila",[0,6071,15,23,8,0]],
    into_slope:[6071,[37,61],1,[15,24],[15,23],2,"Primeira caverna para base de Lanakila",[0,6112,16,8,2,0]],
  }.freeze
  MEMORY={ROWLET:[:FIREMEMORY,53,160],LITTEN:[:WATERMEMORY,55,160],POPPLIO:[:GRASSMEMORY,53,160]}.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ask; pbConfirmMessage("Gladion: Antes da Liga, você me enfrenta uma última vez?"); end
    def starter
      rock=BlueAlolaV01School.seal("alola:usum:lanakila:gladion")
      rock && rock["starter"].to_s.upcase.to_sym
    end
    def ready?
      H.complete? && MEMORY.key?(starter) && [6071,6112].all? { |id| File.file?("Data/Map#{id}.rxdata") }
    end
    def state
      return unless ready?
      s=$PokemonGlobal.instance_variable_get(FIELD) || :waiting
      s if [:waiting,:won,:rewarded].include?(s)
    end
    def cleared?; state==:rewarded; end
    def cross?(key)
      return false unless state && !$PokemonGlobal.surfing
      return false if [:into_ice,:into_slope].include?(key) && !cleared?
      *args,label,dest=PORTS.fetch(key)
      e=X.actor(*args,"Alola V01: "+label)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01Lanakila.cross?(:#{key})"],dest,[],[]])
    end
    def owns?
      e=X.actor(6112,[26,43],3,[12,35],[12,36],8,"Alola V01: Gladion na subida do Monte Lanakila")
      e && e.character_name=="AlolaV01SkullGrunt" &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01Lanakila.gladion"],[]])
    end
    def team
      memory,lucario,base=MEMORY.fetch(starter)
      rows=[
        [:CROBAT,0,53,0,:INNERFOCUS,[:ACROBATICS,:CROSSPOISON],nil],
        [:ZOROARK,0,53,0,:ILLUSION,[:NIGHTDAZE,:HYPERVOICE,:GRASSKNOT],:DARKINIUMZ],
        [:SILVALLY,0,55,2,:RKSSYSTEM,[:CRUNCH,:CRUSHCLAW,:XSCISSOR,:MULTIATTACK],memory],
        [:LUCARIO,0,lucario,0,:INNERFOCUS,[:AURASPHERE,:METALCLAW,:QUICKATTACK],nil],
      ]
      T.build_trainer("Gladion",:ALOLA_V01_GLADION_QA,0,base,rows)
    end
    def gladion
      @outcome=:blocked
      return unless state && owns?
      if state==:waiting
        return @outcome=:declined unless ask
        result=T.trainer_battle(:lanakila_gladion,team,owner:proc { state==:waiting && owns? })
        return @outcome=result unless result==:won
        $PokemonGlobal.instance_variable_set(FIELD,:won)
      end
      return @outcome=:already_rewarded if cleared?
      return @outcome=:missing_catalog unless GameData::Item.exists?(:PPMAX)
      return @outcome=:bag_full unless $bag.can_add?(:PPMAX,1) && pbReceiveItem(:PPMAX,1)
      $PokemonGlobal.instance_variable_set(FIELD,:rewarded)
      $game_self_switches[[6112,3,"A"]]=true
      $game_map.refresh
      say("Gladion: Lillie pediu que eu lhe entregasse isso. Continue vencendo lá em cima.")
      @outcome=:pp_max
    end
  end
end
