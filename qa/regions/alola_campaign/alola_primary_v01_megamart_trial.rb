# frozen_string_literal: true
require_relative "alola_primary_v01_megamart_approach"
require_relative "alola_primary_v01_hauoli_story"

module BlueAlolaV01MegamartTrial
  P=BlueAlolaV01MegamartApproach
  X=P::X
  L=P::L
  A=P::A
  INV=P::INV
  W=BlueAlolaV01OwnedWild
  MAP=6104
  FIELD=:@blue_alola_v01_megamart_photos
  SEQ=[:conveyor,:cart,:dolls].freeze
  ROSTERS={
    conveyor:[:GASTLY,0,30,0,:LEVITATE,[:CURSE,:CONFUSERAY,:MEANLOOK,:HYPNOSIS],nil],
    cart:[:HAUNTER,0,30,0,:LEVITATE,[:LICK,:NIGHTSHADE,:SUCKERPUNCH,:HYPNOSIS],nil],
    dolls:[:GENGAR,0,30,0,:CURSEDBODY,[:NIGHTSHADE,:SHADOWPUNCH,:SHADOWBALL,:HYPNOSIS],nil],
  }.freeze
  CUES={
    conveyor:"A esteira do caixa começou a se mover sozinha.",
    cart:"O carrinho no corredor oeste começou a tremer.",
    dolls:"As bonecas se levantaram atrás das prateleiras.",
  }.freeze
  PORTS={
    into_aisles:[6066,[58,45],2,[28,17],[28,18],8,"Alola V01: Porta do Megamart",[0,6104,17,22,8,0]],
    out_aisles:[6104,[36,44],1,[17,23],[17,22],2,"Alola V01: Megamart para o pátio",[0,6066,28,18,2,0]],
    into_back:[6104,[36,44],2,[18,3],[18,4],8,"Alola V01: Prateleiras para sala do fundo",[0,6104,17,42,8,0]],
    out_back:[6104,[36,44],3,[17,43],[17,42],2,"Alola V01: Sala do fundo para prateleiras",[0,6104,18,4,2,0]],
  }.freeze
  ACTORS={
    conveyor:[4,[22,18],[22,19],8,"Esteira com Gastly",""],
    cart:[5,[5,10],[5,11],8,"Carrinho com Haunter",""],
    dolls:[6,[21,6],[21,7],8,"Bonecas com Gengar",""],
    illusion:[7,[19,4],[19,5],8,"A falsa Acerola","NPC 28"],
    totem:[8,[17,36],[17,35],2,"Totem Mimikyu","Followers/MIMIKYU"],
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def finder?; BlueAlolaV01HauoliStory.state&.include?("finder"); end
    def ready?; P.instructed? && finder? && File.file?("Data/Map#{MAP}.rxdata"); end
    def state
      return nil unless ready?
      d=$PokemonGlobal.instance_variable_get(FIELD)
      d={round:0,refused:0,illusion:false} if d.nil?
      d if d.is_a?(Hash) && d.keys.sort==%i[illusion refused round] && (0..3).include?(d[:round]) &&
        (0..3).include?(d[:refused]) && [true,false].include?(d[:illusion]) &&
        (d[:round]==3 || (d[:refused]==0 && !d[:illusion])) && (!d[:illusion] || d[:refused]==3)
    end
    def set(key,value); $PokemonGlobal.instance_variable_set(FIELD,state.merge(key=>value)); end
    def ready_for_totem?; state && state[:illusion]; end
    def port?(key)
      return false unless state && (![:into_back,:out_back].include?(key) || ready_for_totem?)
      *args,to=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01MegamartTrial.#{key}?"],to,[],[]])
    end
    def into_aisles?; port?(:into_aisles); end
    def out_aisles?; port?(:out_aisles); end
    def into_back?; port?(:into_back); end
    def out_back?; port?(:out_back); end

    def owns?(key)
      id,xy,at,dir,name,sprite=ACTORS.fetch(key)
      e=X.actor(MAP,[36,44],id,xy,at,dir,"Alola V01: "+name)
      e && e.character_name==sprite && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01MegamartTrial.#{key}"],[]])
    end
    def ghost(key)
      st=state
      return :blocked unless st && owns?(key)
      return :already_photographed if SEQ.first(st[:round]).include?(key)
      return :not_next unless SEQ[st[:round]]==key
      say(CUES.fetch(key))
      return :declined unless ask("Abrir o Poké Finder e tirar uma foto?")
      return :blocked unless state==st && owns?(key)
      say("A foto revelou #{ROSTERS.fetch(key)[0].to_s.capitalize}! Ele parte para cima.")
      decision=W.play([:megamart_photo,key],ROSTERS.fetch(key),owner:proc { state==st && owns?(key) })
      return decision unless decision==:won
      set(:round,st[:round]+1)
      if state[:round]==3
        $game_self_switches[[MAP,7,"B"]]=true
        $game_map.need_refresh=true
      end
      :photographed
    end
    def conveyor; @outcome=ghost(:conveyor); end
    def cart; @outcome=ghost(:cart); end
    def dolls; @outcome=ghost(:dolls); end
    def illusion
      @outcome=:blocked
      st=state
      return unless st && st[:round]==3 && !st[:illusion] && owns?(:illusion)
      while state[:refused]<3
        say("Acerola?: Saia do mercado. Agora.")
        return @outcome=:left_alone unless ask("Recusar e continuar a prova?")
        set(:refused,state[:refused]+1)
      end
      return @outcome=:declined unless ask("Fotografar a falsa Acerola com o Poké Finder?")
      return unless owns?(:illusion)
      set(:illusion,true)
      $game_self_switches[[MAP,7,"A"]]=true
      $game_map.need_refresh=true
      say("A imagem sumiu. A porta da sala do fundo se abriu.")
      @outcome=:revealed
    end
    def totem
      @outcome=:blocked
      return unless ready_for_totem? && owns?(:totem)
      if defined?(BlueAlolaV01MimikyuTrial)
        @outcome=BlueAlolaV01MimikyuTrial.challenge
      else
        say("O Poké Finder encontrou Mimikyu no escuro.")
        @outcome=:awaiting_totem
      end
    end
  end
end
