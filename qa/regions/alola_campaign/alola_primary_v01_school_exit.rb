# frozen_string_literal: true
require_relative "alola_school_exit"
require_relative "alola_primary_v01_school_gifts"

module BlueAlolaV01SchoolExit
  S=BlueAlolaV01School
  G=BlueAlolaV01SchoolGifts
  A=BlueAlolaFirstHauPrimary
  L=BlueAlolaPrimaryV01Lab
  P=AlolaSchoolExit
  FIELD=:@blue_alola_v01_school_exit
  EMILY_DELTA=:@blue_alola_v01_school_emily_prize_delta
  CALL="BlueAlolaV01SchoolExit.interact"
  K="AlolaV01KukuiKanto"
  F="AlolaV01LillieKanto"
  TAUROS="AlolaV01SchoolTauros"
  ROWS={
    ilima: ["Ilima",6095,7,[18,25],[18,26],8,K,:ilima_intro,:school_upstairs],
    lillie: ["Lillie: saída da escola",6030,9,[26,25],[26,24],2,F,:lillie_departure,:school_yard],
    hala: ["Hala: pedido em Hauoli",6010,13,[5,54],[5,55],8,K,:hala_tauros_request,:hauoli_approach],
    tauros: ["Tauros",6010,14,[3,54],[4,54],4,TAUROS,:tauros_cleared,:hauoli_approach]
  }.transform_values { |x| x.map(&:freeze).freeze }.freeze
  TOKENS=ROWS.to_h { |role,_| [role,Object.new.freeze] }.merge(emily:S::TOKENS.fetch(:emily)).freeze
  CUES={
    ilima:"Ilima: Sou o capitão Ilima. Quando estiver pronto, espero você no meu desafio.",
    lillie:"Lillie: Você terminou as batalhas da Escola. Posso mostrar a cidade agora.",
    hala:"Hala: O Tauros está inquieto. Tente fazer um carinho nele antes de seguirmos.",
    tauros:"Tauros sossegou. Hala levou o Tauros para longe da passagem."
  }.freeze

  class << self
    attr_reader :outcome

    def say(line); pbMessage(line); end
    def pet?; pbConfirmMessage("Fazer carinho no Tauros?"); end

    def policy
      ctx=S.context
      return nil unless ctx && S.announced? && G.received?(:emily)
      done=S.progress($PokemonGlobal.instance_variable_get(S::WINS))
      previous=$PokemonGlobal.instance_variable_get(FIELD)
      v=P.new(school:done,owner:ctx[0],edition:ctx[1],actors:TOKENS,prior:previous)
      return nil unless v.checkpoint
      return v unless previous.nil?
      delta=$PokemonGlobal.instance_variable_get(EMILY_DELTA)
      receipt=S.seal("alola:usum:school:emily_delta")
      return nil unless delta.is_a?(Hash) && receipt &&
        delta.keys.sort==%w[after before edition key owner starter].sort &&
        delta.slice("edition","key","owner","starter")==receipt &&
        delta["before"].is_a?(Integer) && delta["before"]>=0 && delta["after"]==delta["before"]+P::QUANTITY
      before=delta["before"].zero? ? {} : {P::PRIZE=>delta["before"]}
      after={P::PRIZE=>delta["after"]}
      v.accept_prize(actor:TOKENS.fetch(:emily),scene: :school_upstairs,before:before,after:after) ? v : nil
    end

    def ready?
      p=policy
      p && p.enter_hauoli? && $game_self_switches[[6010,14,"A"]]==true
    end

    def owned_actor?(row)
      name,mid,i,xy,stand,face,sprite=row
      return S.at_owned_event?(row,CALL) unless mid==6010
      return nil unless A.position==[mid,*stand] && $game_player.direction==face &&
        [$game_map.width,$game_map.height]==[68,65]
      actor=L.actor?(i,"Alola V01: "+name,*xy,sprite)
      actor if actor && L.exact_commands?(actor.list,[355,0],[[CALL],[]])
    end

    def interact
      @outcome=play
    end

    def play
      choice=ROWS.find { |_,r| owned_actor?(r) }
      p=policy
      return :no_story unless choice && p
      role,row=choice
      signal,scene=row.last(2)
      return :wait_for_prior unless p.stage==signal
      if role==:tauros
        event=owned_actor?(row)
        return :wait_for_prior unless event && !$game_player.passable?(4,54,4)
        return :declined unless pet?
        return :wait_for_prior unless owned_actor?(row).equal?(event)
        event.move_generic(8)
        return :occupied unless [event.x,event.y]==[3,53] && $game_player.passable?(4,54,4)
        A.need(p.advance(signal:signal,actor:TOKENS.fetch(role),scene:scene),"Tauros move lacks authentic policy")
        $game_self_switches[[6010,14,"A"]]=true
        $game_map.need_refresh=true
      else
        return :wait_for_prior unless p.advance(signal:signal,actor:TOKENS.fetch(role),scene:scene)
      end
      $PokemonGlobal.instance_variable_set(FIELD,p.checkpoint)
      say(CUES.fetch(role))
      role==:tauros ? :cleared : :announced
    end
  end
end
