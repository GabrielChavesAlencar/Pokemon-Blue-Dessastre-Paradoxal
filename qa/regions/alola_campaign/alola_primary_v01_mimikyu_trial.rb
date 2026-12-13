# frozen_string_literal: true
require_relative "alola_primary_v01_megamart_trial"
module BlueAlolaV01MimikyuTrial
  P=BlueAlolaV01MegamartTrial
  W=P::W
  A=P::A
  INV=P::INV
  X=P::X
  L=P::L
  FIELD=:@blue_alola_v01_acerola_mimikyu
  AURA=[:ATTACK,1,:DEFENSE,1,:SPECIAL_ATTACK,1,:SPECIAL_DEFENSE,1,:SPEED,1].freeze
  TOTEM=[:MIMIKYU,0,35,1,:DISGUISE,[:SHADOWCLAW,:PLAYROUGH,:LEECHLIFE,:SLASH],:LUMBERRY].freeze
  ALLIES=[
    {species: :BANETTE,level:32,ability: :INSOMNIA,moves:[:SCREECH,:WILLOWISP,:FEINTATTACK,:CURSE],item:nil}.freeze,
    {species: :JELLICENT,level:33,gender:0,ability: :CURSEDBODY,moves:[:WATERPULSE,:SNORE,:SPITE,:NIGHTSHADE],item:nil}.freeze,
  ].freeze
  CRYSTAL=:GHOSTIUMZ
  BALL=:DUSKBALL
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def state
      return nil unless P.ready_for_totem?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if (0..3).include?(n)
    end
    def set(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def cleared?; state && state>=2; end
    def can_open_haina?; cleared? && $bag.has?(CRYSTAL); end

    def challenge
      return :blocked unless state && P.owns?(:totem)
      return :already_won if state>=1
      say("O Poké Finder ligou sozinho. Há algo atrás de você!")
      return :declined unless ask("Girar a câmera e fotografar Mimikyu?")
      return :blocked unless state==0 && P.owns?(:totem)
      d=W.play([:mimikyu,:totem],TOTEM,owner:proc { state==0 && P.owns?(:totem) },
        aura:AURA,allies:ALLIES,adaptive_sos:true)
      return d unless d==:won
      set(1)
      $game_self_switches[[6066,3,"B"]]=true
      return_to_acerola
      :won
    end
    def return_to_acerola
      A.need(state==1 && A.position==[6104,17,35] && $scene.is_a?(Scene_Map) &&
        !$game_temp.player_transferring,"Mimikyu return cutscene lost ownership")
      pbFadeOutIn do
        $game_temp.player_new_map_id=6066
        $game_temp.player_new_x=28
        $game_temp.player_new_y=18
        $game_temp.player_new_direction=2
        $scene.transfer_player
        $game_map.autoplay
        $game_map.refresh
      end
      A.need(A.position==[6066,28,18] && state==1,"Mimikyu victory returned to the wrong doorstep")
      say("Acerola: Volte aqui com a foto. A prova acabou!")
    end
    def reward_actor?
      a=X.actor(6066,[58,45],3,[30,17],[30,18],8,"Alola V01: Acerola entrega Ghostium Z")
      a && a.character_name=="NPC 28" && L.exact_commands?(a.list,[355,0],[["BlueAlolaV01MimikyuTrial.acerola"],[]])
    end
    def acerola
      @outcome=award
    end
    def award
      stage=state
      return :blocked unless stage && stage>=1 && reward_actor?
      return :already_awarded if stage==3
      return :missing_catalog unless GameData::Item.exists?(CRYSTAL) && GameData::Item.get(CRYSTAL).has_flag?("ZCrystal") &&
        GameData::Item.exists?(BALL)
      old=INV.inventory
      if stage==1
        unless $bag.has?(CRYSTAL) || ($bag.can_add?(CRYSTAL,1) && $bag.add(CRYSTAL,1))
          A.need(INV.inventory==old,"Acerola changed full bag before Ghostium Z")
          return :bag_full
        end
        A.need(INV.inventory==old.merge(CRYSTAL=>[old.fetch(CRYSTAL,0),1].max),"Ghostium Z duplicated")
        set(2)
        say("Acerola: Ghostium Z é seu. Com o golpe Fantasma certo, use Never-Ending Nightmare.")
        say("Acerola: Já pode explorar o salão. Mas tem certeza de que viu uma sala no fundo? Aqui nunca houve uma.")
      end
      old=INV.inventory
      unless $bag.can_add?(BALL,10) && $bag.add(BALL,10)
        A.need(INV.inventory==old,"Acerola gave partial Dusk Balls")
        say("Acerola: As dez Dusk Balls ficam comigo até você ter espaço.")
        return :balls_pending
      end
      A.need(INV.inventory==old.merge(BALL=>old.fetch(BALL,0)+10),"Acerola gave a wrong Dusk Ball quantity")
      set(3)
      say("Acerola: Pegue estas dez Dusk Balls.")
      :awarded
    end
  end
end
