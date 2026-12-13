# frozen_string_literal: true
require_relative "alola_primary_v01_hokulani_bus"

module BlueAlolaV01HokulaniObservatory
  P=BlueAlolaV01HokulaniBus
  X=P::X
  L=P::L
  FIELD=:@blue_alola_v01_sophocles_charjabug
  PORTS={
    into_obs:[6059,[66,95],5,[21,9],[21,10],8,"Alola V01: Monte Hokulani para Observatório",[0,6060,14,13,8,0],0],
    out_obs:[6060,[30,72],1,[14,14],[14,13],2,"Alola V01: Observatório para Monte Hokulani",[0,6059,21,10,2,0],0],
    into_hall:[6060,[30,72],2,[14,5],[14,6],8,"Alola V01: Saguão Hokulani para corredor",[0,6060,14,27,8,0],0],
    out_hall:[6060,[30,72],3,[14,28],[14,27],2,"Alola V01: Corredor Hokulani para saguão",[0,6060,14,6,2,0],0],
    into_tech:[6060,[30,72],4,[14,22],[14,23],8,"Alola V01: Corredor para sala de Sophocles",[0,6060,14,47,8,0],0],
    out_tech:[6060,[30,72],5,[14,48],[14,47],2,"Alola V01: Sala de Sophocles para corredor",[0,6060,14,23,2,0],0],
    into_room:[6060,[30,72],6,[23,22],[23,23],8,"Alola V01: Corredor para sala Charjabug",[0,6060,15,70,8,0],3],
    out_room:[6060,[30,72],7,[15,71],[15,70],2,"Alola V01: Sala Charjabug para corredor",[0,6060,23,23,2,0],3],
  }.freeze
  ACTORS={
    sophocles:[6060,[30,72],8,[14,39],[14,40],8,"Alola V01: Sophocles no Observatório","AlolaV01KukuiKanto"],
    panel:[6060,[30,72],9,[15,65],[15,66],8,"Alola V01: Painel da prova de Charjabug",""],
    bug_one:[6059,[66,95],6,[21,24],[21,25],8,"Alola V01: Charjabug perto da terra oeste","Followers/CHARJABUG"],
    bug_two:[6059,[66,95],7,[23,25],[23,26],8,"Alola V01: Charjabug perto da terra leste","Followers/CHARJABUG"],
    bug_bus:[6059,[66,95],8,[12,15],[13,15],4,"Alola V01: Charjabug perto do ônibus","Followers/CHARJABUG"],
  }.freeze
  BUGS=[:bug_one,:bug_two,:bug_bus].freeze
  EMPTY={phase:0,found:[].freeze}.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def state
      return nil unless P.observatory_ready?
      r=$PokemonGlobal.instance_variable_get(FIELD) || EMPTY
      return nil unless r.is_a?(Hash) && r.keys.sort==[:found,:phase] && (0..3).include?(r[:phase]) &&
        r[:found].is_a?(Array) && r[:found].uniq==r[:found] && (r[:found]-BUGS).empty? &&
        (!r[:found].include?(:bug_bus) || r[:found].take(2).sort==[:bug_one,:bug_two]) &&
        (r[:phase]!=0 || r[:found].empty?) && (r[:phase]<2 || r[:found].length==3)
      return nil unless BUGS.all? { |k| ($game_self_switches[[6059,ACTORS[k][2],"A"]]==true)==r[:found].include?(k) }
      return nil unless ($game_self_switches[[6059,8,"B"]]==true)==(r[:found].length>=2)
      r
    end
    def record(phase,found); $PokemonGlobal.instance_variable_set(FIELD,{phase:phase,found:found.dup.freeze}.freeze); end
    def puzzle_ready?; state && state[:phase]==3; end

    def crossing?(key)
      *args,dest,minimum=PORTS.fetch(key)
      r=state
      return false unless r && r[:phase]>=minimum && !$PokemonGlobal.surfing && File.file?("Data/Map6060.rxdata")
      e=X.actor(*args)
      e && e.character_name.empty? && e.opacity==0 &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01HokulaniObservatory.#{key}?"],dest,[],[]])
    end
    def into_obs?; crossing?(:into_obs); end
    def out_obs?; crossing?(:out_obs); end
    def into_hall?; crossing?(:into_hall); end
    def out_hall?; crossing?(:out_hall); end
    def into_tech?; crossing?(:into_tech); end
    def out_tech?; crossing?(:out_tech); end
    def into_room?; crossing?(:into_room); end
    def out_room?; crossing?(:out_room); end

    def owns?(key)
      *args,sprite=ACTORS.fetch(key)
      e=X.actor(*args)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01HokulaniObservatory.#{key}"],[]])
    end

    def sophocles
      @outcome=:blocked
      r=state
      return unless r && owns?(:sophocles)
      if defined?(BlueAlolaV01FinalPetals) && BlueAlolaV01FinalPetals.yellow_ready?
        return @outcome=BlueAlolaV01FinalPetals.sophocles
      end
      case r[:phase]
      when 0
        say("Sophocles: Alguns Charjabug saíram do observatório. Pode procurá-los do lado de fora?")
        [6,7].each { |i| $game_self_switches[[6059,i,"B"]]=true }
        record(1,[])
        @outcome=:search
      when 1
        say("Sophocles: Ainda faltam #{3-r[:found].length} Charjabug.")
        @outcome=:more_to_find
      when 2
        say("Sophocles: Obrigado! Agora volte ao corredor e entre pela porta colorida. O circuito está pronto.")
        record(3,r[:found])
        @outcome=:ready
      else
        say("Sophocles: A prova está na sala da grade 3×3.")
        @outcome=:already_ready
      end
    end

    def bug_one; @outcome=find(:bug_one); end
    def bug_two; @outcome=find(:bug_two); end
    def bug_bus; @outcome=find(:bug_bus); end

    def find(k)
      r=state
      return :blocked unless r && r[:phase]==1 && !r[:found].include?(k) && owns?(k) &&
        (k!=:bug_bus || r[:found].length==2)
      found=r[:found]+[k]
      $game_self_switches[[6059,ACTORS[k][2],"A"]]=true
      $game_self_switches[[6059,8,"B"]]=true if found.length==2
      record(found.length==3 ? 2 : 1,found)
      $game_map.need_refresh=true
      say(found.length==2 ? "O último Charjabug correu para perto do ônibus!" : "Charjabug voltou para Sophocles.")
      :found
    end

    def panel
      @outcome=:blocked
      return unless puzzle_ready? && owns?(:panel)
      @outcome=defined?(BlueAlolaV01SophoclesTrial) ? BlueAlolaV01SophoclesTrial.interact : :awaiting_puzzle
    end
  end
end
