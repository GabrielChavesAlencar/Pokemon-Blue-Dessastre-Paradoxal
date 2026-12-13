# frozen_string_literal: true
require_relative "alola_primary_v01_wela_trial"

module BlueAlolaV01DividingPeak
  W=BlueAlolaV01WelaTrial
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  FIELD=:@blue_alola_v01_dividing_peak
  STAGES=[:mohn,:guide,:recon].freeze
  PORTS={
    into_cave:[6016,[44,42],4,[9,25],[8,25],6,"Alola V01: Rota 7 para Dividing Peak",[0,6047,8,30,8,0]],
    into_seven:[6047,[17,32],1,[8,31],[8,30],2,"Alola V01: Dividing Peak para Rota 7",[0,6016,8,25,4,0]],
    into_eight:[6047,[17,32],2,[8,0],[8,1],8,"Alola V01: Dividing Peak para Rota 8",[0,6017,49,14,4,0]],
    out_eight:[6017,[52,39],1,[50,14],[49,14],6,"Alola V01: Rota 8 para Dividing Peak",[0,6047,8,1,2,0]],
  }.freeze
  ACTORS={
    mohn:[6016,[44,42],3,[2,33],[2,32],2,"Alola V01: Mohn na Rota 7","AlolaV01KukuiKanto"],
    guard:[6016,[44,42],5,[9,28],[8,28],6,"Alola V01: Guia da passagem de Dividing Peak","AlolaV01LillieKanto"],
    recon:[6047,[17,32],3,[8,16],[8,17],8,"Alola V01: Ultra Recon no túnel","AlolaV01KukuiKanto"]
  }.freeze
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end
    def state
      return nil unless W.completed?
      row=$PokemonGlobal.instance_variable_get(FIELD)
      row=0 if row.nil?
      row if (0..3).include?(row) && [3,4].all? { |i| ($game_self_switches[[6047,i,"A"]]==true)==(row==3) }
    end
    def entered_pelago_story?; state && state>=1; end

    def owns?(key)
      *args,graphic=ACTORS.fetch(key)
      e=X.actor(*args)
      e && e.character_name==graphic &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01DividingPeak.#{key}"],[]])
    end

    def crossing?(key)
      stage=state
      return false unless stage && stage>=2 && (![:into_eight,:out_eight].include?(key) || stage==3) &&
        !$PokemonGlobal.surfing && [6016,6047,6017].all? { |i| File.file?("Data/Map#{i}.rxdata") }
      *args,dest=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.character_name.empty? && e.opacity==0 &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01DividingPeak.#{key}?"],dest,[],[]])
    end
    def into_cave?; crossing?(:into_cave); end
    def into_seven?; crossing?(:into_seven); end
    def into_eight?; crossing?(:into_eight); end
    def out_eight?; crossing?(:out_eight); end

    def mohn
      @outcome=:blocked
      n=state
      return unless n && owns?(:mohn)
      if n>=1
        say("Mohn: Os Pokémon das suas Boxes poderão passar um tempo no Poké Pelago.")
        return @outcome=:already_seen
      end
      say("Mohn: Sou Mohn! Poké Pelago é um conjunto de ilhas para os seus Pokémon das Boxes.")
      say("Mohn: A guia do túnel está mais adiante, se quiser seguir a jornada.")
      $PokemonGlobal.instance_variable_set(FIELD,1)
      @outcome=:seen
    end

    def guard
      @outcome=:blocked
      n=state
      return unless n && owns?(:guard)
      if n==0
        say("Guia: Antes de seguir, fale com Mohn perto da saída do vulcão.")
      elsif n==1
        say("Guia: Com a prova de Kiawe concluída, o Túnel Dividing Peak está liberado.")
        $PokemonGlobal.instance_variable_set(FIELD,2)
        @outcome=:open
      else
        say("Guia: Pode seguir pelo túnel.")
        @outcome=:already_open
      end
    end

    def recon
      @outcome=:blocked
      return unless state==2 && owns?(:recon)
      other=$game_map.events[4]
      return unless other && [other.x,other.y,other.character_name]==[9,16,"AlolaV01LillieKanto"] &&
        other.list.map(&:code)==[0]
      root=BlueAlolaV01Route5Story.state
      return unless root && ["ULTRA_SUN","ULTRA_MOON"].include?(root["edition"])
      voices=BlueAlolaV01Route2Recon::PAIRS.fetch(root["edition"])
      say("#{voices[0]}: Estamos investigando as mudanças nas leituras de aura neste túnel.")
      say("#{voices[1]}: Imagine o que aconteceria com Alola se a sua luz fosse tomada também.")
      say("A dupla deixa a passagem em direção à Rota 8.")
      $PokemonGlobal.instance_variable_set(FIELD,3)
      [3,4].each { |i| $game_self_switches[[6047,i,"A"]]=true }
      $game_map.need_refresh=true
      @outcome=:recon_left
    end
  end
end
