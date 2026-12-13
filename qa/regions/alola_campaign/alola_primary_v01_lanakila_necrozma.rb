# frozen_string_literal: true
require_relative "alola_primary_v01_lanakila_pass"
module BlueAlolaV01LanakilaNecrozma
  P=BlueAlolaV01LanakilaPass; T=P::B::T; W=T::W
  FIELD=:@blue_alola_v01_crater_necrozma
  CRYSTAL=:ULTRANECROZIUMZ
  PROFILE=[:NECROZMA,0,65,2,:PRISMARMOR,[:PHOTONGEYSER,:IRONDEFENSE,:POWERGEM,:NIGHTSLASH].freeze,nil].freeze
  ROWS={
    necrozma:[7,[13,53],[13,54],"Necrozma ferido na cratera","Followers/NECROZMA"],
    colress:[8,[17,53],[17,54],"Colress aguarda na cratera","NPC_USUM_Colress"],
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ask; pbConfirmMessage("Dar um pouco de luz do seu Anel Z a Necrozma?"); end
    def owns?(k)
      i,xy,at,label,art=ROWS.fetch(k)
      e=T::X.actor(6113,P::OUT,i,xy,at,8,"Alola V01: "+label)
      e && e.character_name==art &&
        T::L.exact_commands?(e.list,[355,0],[["BlueAlolaV01LanakilaNecrozma.#{k}"],[]])
    end
    def state
      return unless P.ready?
      v=$PokemonGlobal.instance_variable_get(FIELD) || [:waiting,0]
      v if v.is_a?(Array) && v.length==2 && [:waiting,:gone,:caught,:gifted].include?(v[0]) &&
        v[1].is_a?(Integer) && v[1]>=0
    end
    def defenses
      return 0 unless defined?(BlueAlolaV01League) && BlueAlolaV01League.respond_to?(:defense_count)
      BlueAlolaV01League.defense_count
    end
    def awaken
      r=state
      return unless r && r[0]==:gone && defenses>r[1]
      $PokemonGlobal.instance_variable_set(FIELD,[:waiting,defenses])
      $game_self_switches[[6113,7,"A"]]=false
    end
    def necrozma
      @outcome=:blocked
      return unless state && state[0]==:waiting && owns?(:necrozma)
      return @outcome=:declined unless ask
      value=W.play([:lanakila,:necrozma],PROFILE,owner:proc { owns?(:necrozma) && state && state[0]==:waiting },capturable:true,shiny:false)
      return @outcome=value unless [:fainted,:fled,:caught].include?(value)
      $PokemonGlobal.instance_variable_set(FIELD,[value==:caught ? :caught : :gone,defenses])
      $game_self_switches[[6113,7,"A"]]=true
      $game_self_switches[[6113,8,"B"]]=true if value==:caught
      $game_map.refresh
      if value==:caught
        say("Necrozma deixou cair o cristal. Colress se aproxima.")
        grant(CRYSTAL,"A")
      end
      @outcome=value
    end
    def grant(id,switch)
      return true if $game_self_switches[[6113,8,switch]]
      return false unless GameData::Item.exists?(id) && $bag.can_add?(id,1) && pbReceiveItem(id,1)
      $game_self_switches[[6113,8,switch]]=true
    end
    def colress
      @outcome=:blocked
      return unless state && [:caught,:gifted].include?(state[0]) && owns?(:colress)
      return @outcome=:already_gifted if state[0]==:gifted
      say("Colress: Estes aparelhos podem fundir Necrozma com Solgaleo ou Lunala.")
      unless grant(CRYSTAL,"A") && grant(:NSOLARIZER,"C") && grant(:NLUNARIZER,"D")
        say("Colress: Vou guardar o que ainda falta entregar.")
        return @outcome=:pending
      end
      $PokemonGlobal.instance_variable_set(FIELD,[:gifted,state[1]])
      @outcome=:delivered
    end
  end
end
