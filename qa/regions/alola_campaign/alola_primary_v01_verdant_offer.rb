# frozen_string_literal: true
require_relative "alola_primary_v01_route2_center_hau"

module BlueAlolaV01VerdantOffer
  G=BlueAlolaV01VerdantGallery
  A=BlueAlolaFirstHauPrimary
  S=BlueAlolaV01School
  L=BlueAlolaPrimaryV01Lab
  X=BlueAlolaV01Route2Beach
  ID=27
  FIELD=:@blue_alola_v01_verdant_offer
  KEY="alola:usum:verdant:trial_offer"
  NAME="Alola V01: Ilima diante de Verdant"
  CALL="BlueAlolaV01VerdantOffer.interact"
  SPRITE="AlolaV01KukuiKanto"

  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def confirm?; pbConfirmMessage("Ilima: Você quer começar a prova de Verdant Cavern?".dup); end

    def state
      owner=S.seal(KEY)
      return nil unless owner && G.ready?
      receipt=$PokemonGlobal.instance_variable_get(FIELD)
      return owner.merge("started"=>false).freeze if receipt.nil?
      return receipt if receipt==owner.merge("started"=>true)
      nil
    end

    def actor?
      return false unless A.position==[6011,*G::R_STAND] && [$game_map.width,$game_map.height]==[40,36] &&
        $game_player.direction==8 && !$PokemonGlobal.surfing
      i=pbMapInterpreter
      e=i.running? && i.get_self
      e && e.id==ID && L.actor?(ID,NAME,37,7,SPRITE) && L.exact_commands?(e.list,[355,0],[[CALL],[]])
    end

    def interact
      @outcome=play
    end

    def play
      r=state
      return :unavailable unless r && actor?
      if r["started"]
        stage=defined?(BlueAlolaV01VerdantExit) && BlueAlolaV01VerdantExit.state
        return BlueAlolaV01VerdantExit.handle_offer if stage
        return :already_started
      end
      say("Ilima: Procure os Pokémon nos esconderijos. Você não poderá sair até terminar a prova.")
      return :declined unless confirm?
      return :unavailable unless actor? && state==r && verified_gallery?
      $PokemonGlobal.instance_variable_set(FIELD,r.merge("started"=>true).freeze)
      say("Ilima: Sua prova começou.")
      :accepted
    end

    def verified_gallery?
      m=load_data("Data/Map6032.rxdata")
      e=m.events[1]
      p=e && e.pages[0]
      ids=m.events.keys.sort
      first=defined?(BlueAlolaV01VerdantFirstDen) && BlueAlolaV01VerdantFirstDen.exact_page?(m.events[2])
      second=defined?(BlueAlolaV01VerdantSecondDen) && BlueAlolaV01VerdantSecondDen.exact_page?(m.events[3])
      skull=defined?(BlueAlolaV01VerdantSkull) && [4,5].all? { |id| BlueAlolaV01VerdantSkull.exact_page?(m.events[id],id) }
      final=defined?(BlueAlolaV01VerdantFinalDen) && BlueAlolaV01VerdantFinalDen.exact_page?(m.events[6])
      chamber=defined?(BlueAlolaV01VerdantChamber) && BlueAlolaV01VerdantChamber.gallery_page?(m.events[7])
      recon=defined?(BlueAlolaV01VerdantPostRecon) &&
        [8,9].all? { |id| BlueAlolaV01VerdantPostRecon.exact_page?(m.events[id],id) }
      known=(ids==[1] || (ids==[1,2] && first) || (ids==[1,2,3] && first && second) ||
        (ids==[1,2,3,4,5] && first && second && skull) ||
        (ids==[1,2,3,4,5,6] && first && second && skull && final) ||
        (ids==[1,2,3,4,5,6,7] && first && second && skull && final && chamber) ||
        (ids==[1,2,3,4,5,6,7,8,9] && first && second && skull && final && chamber && recon))
      [m.width,m.height]==[36,29] && known && m.encounter_list.empty? &&
        e && [e.x,e.y]==[15,28] &&
        L.exact_commands?(p.list,[111,201,412,0],[[12,"BlueAlolaV01VerdantOffer.can_return?"],[0,6011,*G::R_STAND,8,0],[],[]])
    rescue Errno::ENOENT
      false
    end

    def valid?(e,cnd,target)
      e && L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01VerdantOffer.#{cnd}?"],target,[],[]])
    end

    def can_enter?
      r=state
      r && r["started"] && valid?(X.actor(6011,[40,36],25,[37,9],G::R_STAND,2,
        "Alola V01: Rota 2 para galeria de Verdant"),"can_enter",[0,6032,*G::V_STAND,8,0])
    end

    def can_return?
      r=state
      return false unless r && valid?(X.actor(6032,[36,29],1,[15,28],G::V_STAND,2,
        "Alola V01: Galeria de Verdant para Rota 2"),"can_return",[0,6011,*G::R_STAND,8,0])
      if r["started"]
        post=defined?(BlueAlolaV01VerdantPostRecon) && BlueAlolaV01VerdantPostRecon.state
        return true if post && post["seen"] && verified_gallery?
        say("A prova ainda não terminou.")
        return false
      end
      true
    end
  end
end
