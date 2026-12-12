# frozen_string_literal: true
require_relative "alola_primary_v01_hauoli_story"

module BlueAlolaV01HauoliCommercial
  A=BlueAlolaFirstHauPrimary
  L=BlueAlolaPrimaryV01Lab
  V=BlueAlolaV01HauoliStory
  F="AlolaV01LillieKanto"
  K="AlolaV01KukuiKanto"
  KEY="alola:usum:hauoli:commercial"
  FIELD=:@blue_alola_v01_hauoli_commercial
  CALL="BlueAlolaV01HauoliCommercial.interact"
  FLOW=%w[boutique stickers malasada].freeze
  ROWS={
    5=>["Lillie na boutique",40,12,40,13,F,:boutique],
    6=>["Ilima nos totens",17,12,17,13,K,:stickers],
    7=>["Primeiro adesivo totêmico",18,12,18,13,K,:first_sticker],
    8=>["Hau na loja de Malasadas",29,22,29,23,K,:malasada]
  }.transform_values(&:freeze).freeze
  CUES={
    boutique:"Lillie: Esta é a boutique de Hau'oli. É aqui que os treinadores escolhem os acessórios.",
    stickers:"Ilima: Os adesivos totêmicos ficam espalhados por Alola. Há um bem aqui, ao lado do Centro Pokémon.",
    first_sticker:"Você recolheu seu primeiro adesivo totêmico de Alola.",
    malasada:"Hau: Chegamos à loja de Malasadas!"
  }.freeze

  class << self
    attr_reader :outcome
    def say(line); pbMessage(line); end

    def owner
      V.state&.include?("finder") && BlueAlolaV01School.seal(KEY)
    end

    def state
      s=owner
      return nil unless s
      r=$PokemonGlobal.instance_variable_get(FIELD)
      return s.merge("cues"=>[].freeze,"stickers"=>[].freeze).freeze unless r
      return nil unless r.is_a?(Hash) && r.size==6 && r.slice("owner","edition","starter","key")==s
      c,t=r.values_at("cues","stickers")
      return nil unless c.is_a?(Array) && c==FLOW.first(c.size) &&
        (t==[] || (t==["hauoli_center_east"] && c.include?("stickers")))
      r
    end

    def interact
      @outcome=play
    end

    def play
      return :unavailable unless $game_map.map_id==6001 && [$game_map.width,$game_map.height]==[86,51]
      event=pbMapInterpreter.running? && pbMapInterpreter.get_self
      row=event && ROWS[event.id]
      st=state
      return :unavailable unless row && st
      name,x,y,sx,sy,sprite,act=row
      return :unavailable unless A.position==[6001,sx,sy] && $game_player.direction==8 &&
        L.actor?(event.id,"Alola V01: "+name,x,y,sprite) &&
        L.exact_commands?(event.list,[355,0],[[CALL],[]])
      c,t=st.values_at("cues","stickers")
      if act==:first_sticker
        return :not_yet unless c.include?("stickers")
        return :already_recorded if t.include?("hauoli_center_east")
        nxt=st.merge("stickers"=>["hauoli_center_east"].freeze).freeze
        $game_self_switches[[6001,7,"A"]]=true
        $game_map.need_refresh=true
      else
        return :already_recorded if c.include?(act.to_s)
        return :not_yet unless FLOW[c.size]==act.to_s
        nxt=st.merge("cues"=>(c+[act.to_s.freeze]).freeze).freeze
      end
      $PokemonGlobal.instance_variable_set(FIELD,nxt)
      say(CUES.fetch(act))
      :recorded
    end
  end
end
