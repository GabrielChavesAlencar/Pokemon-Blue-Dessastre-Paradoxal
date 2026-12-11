# frozen_string_literal: true
# Hau'oli prologue candidate. Photo spot is a gameplay adaptation, not 3DS camera UI.
require_relative "alola_primary_v01_school_exit"

module BlueAlolaV01HauoliStory
  X=BlueAlolaV01SchoolExit
  S=BlueAlolaV01School
  A=BlueAlolaFirstHauPrimary
  L=BlueAlolaPrimaryV01Lab
  CITY=6001
  BUREAU=6096
  FIELD=:@blue_alola_v01_hauoli_greeting_and_finder
  KEY="alola:usum:hauoli:arrival_and_finder"
  RANK=[:arrival,:hau_at_bureau,:finder,:photo].freeze
  F="AlolaV01LillieKanto"
  K="AlolaV01KukuiKanto"
  ROWS={
    arrival: ["Lillie: boas-vindas a Hauoli",CITY,2,[79,35],[80,35],4,F,"greet"],
    hau_at_bureau: ["Hau no Bureau",BUREAU,2,[14,11],[13,11],6,K,"visit_with_hau"],
    finder: ["atendente do Poke Finder",BUREAU,3,[11,5],[11,6],8,F,"poke_finder"],
    photo: ["Ponto de foto: muro rachado",CITY,4,[50,14],[50,15],8,K,"photo_spot"]
  }.transform_values { |r| r.map(&:freeze).freeze }.freeze
  CUES={
    arrival:"Lillie: Alola! Siga pela orla até o Centro de Informações. Hau vai encontrar você lá.",
    hau_at_bureau:"Hau: Vamos perguntar sobre a função de fotos do Rotom Dex!",
    finder:"Atendente: Pronto. Instalei o Poké Finder no seu Rotom Dex. Experimente junto ao muro do lado de fora.",
    photo:"Rotom registrou o Pikachu que apareceu perto do muro. Ele consta como visto, não como capturado."
  }.freeze

  class << self
    attr_reader :outcome
    def say(lines); pbMessage(lines); end
    def photo_prompt; pbConfirmMessage("Usar o Poké Finder para registrar o Pikachu?"); end

    def owner
      X.ready? && L.upgraded? && S.seal(KEY)
    end

    def state
      key=owner
      return nil unless key && $PokemonGlobal
      before=$PokemonGlobal.instance_variable_get(FIELD)
      return [] unless before
      return nil unless before.is_a?(Hash) && before.size==5 && before.slice("owner","edition","starter","key")==key
      seq=before["progress"]
      return nil unless seq.is_a?(Array) && seq.any? && seq.size<=RANK.size && seq==RANK.first(seq.size).map(&:to_s)
      seq
    end

    def can_enter_bureau?
      return false unless state&.include?("arrival") && $game_player.direction==8 && A.position==[CITY,47,11]
      door=L.actor?(3,"Alola V01: Bureau de Turismo",47,10,F)
      door && L.exact_commands?(door.list,[111,201,412,0],
        [[12,"BlueAlolaV01HauoliStory.can_enter_bureau?"],[0,BUREAU,12,13,8,0],[],[]])
    end

    def actor?(stage)
      name,mid,id,xy,stand,direction,sprite,action=ROWS.fetch(stage)
      return nil unless [CITY,BUREAU].include?($game_map.map_id) && $game_map.map_id==mid &&
        [$game_map.width,$game_map.height]==(mid==CITY ? [86,51] : [24,15]) &&
        A.position==[mid,*stand] && $game_player.direction==direction
      actor=L.actor?(id,"Alola V01: "+name,*xy,sprite)
      actor if actor && L.exact_commands?(actor.list,[355,0],[["BlueAlolaV01HauoliStory."+action],[]])
    end

    def interact(step)
      owner_key=owner
      seq=state
      e=actor?(step)
      return @outcome=:unavailable unless owner_key && seq && e
      return @outcome=:already_seen if seq.include?(step.to_s)
      return @outcome=:not_yet unless RANK[seq.size]==step
      if step==:photo
        return @outcome=:declined unless photo_prompt
        return @outcome=:unavailable unless actor?(step).equal?(e) && state==seq && owner==owner_key
        dex=$player.pokedex
        return @outcome=:missing_dex unless dex && dex.respond_to?(:set_seen) && GameData::Species.exists?(:PIKACHU)
        dex.set_seen(:PIKACHU)
        return @outcome=:unavailable unless dex.seen?(:PIKACHU)
      end
      $PokemonGlobal.instance_variable_set(FIELD,owner_key.merge("progress"=>(seq+[step.to_s.freeze]).freeze).freeze)
      say(CUES.fetch(step))
      @outcome=:recorded
    end
    def greet; interact(:arrival); end
    def visit_with_hau; interact(:hau_at_bureau); end
    def poke_finder; interact(:finder); end
    def photo_spot; interact(:photo); end
  end
end
