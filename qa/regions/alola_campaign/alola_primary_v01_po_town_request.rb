# frozen_string_literal: true
require_relative "alola_primary_v01_mimikyu_trial"
require_relative "alola_primary_v01_life_corridor"
module BlueAlolaV01PoTownRequest
  T=BlueAlolaV01MimikyuTrial
  P=BlueAlolaV01AetherApproach
  H=BlueAlolaV01AetherHouse
  B=BlueAlolaV01LifeCorridor
  W=T::W
  X=T::X
  L=T::L
  A=T::A
  FIELD=:@blue_alola_v01_po_town_request
  STEP=:blue_alola_v01_po_town_request_step
  HOOK=:blue_alola_v01_plumeria_at_aether_house_end
  TYPE=B::PLUMERIA
  PAGER=BlueAlolaV01TaurosCharge::PAGER
  ROSTER=[
    [:GOLBAT,0,37,1,:INNERFOCUS,[:WINGATTACK,:POISONFANG],nil],
    [:SALAZZLE,0,38,1,:CORROSION,[:DRAGONPULSE,:FLAMETHROWER,:SLUDGEBOMB],nil],
  ].freeze
  ACTORS={
    plumeria:[6067,[50,42],5,[38,20],[38,21],8,"Plumeria de volta a Aether House","NPC_USUM_Skull_Grunt_Woman"],
    child:[6103,[26,35],8,[10,8],[10,9],8,"Criança procura Yungoos","NPC_B2W2_Preschooler_Boy"],
    grimsley:[6024,[48,48],3,[34,31],[34,32],8,"Grimsley e a moeda","NPC_B2W2_Grimsley"],
  }.freeze
  CAST=[5,6,7].freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def toss; pbMessage("Grimsley: Cara ou coroa?",["Cara","Coroa","Nenhum dos dois"],4); end
    def active?; !!@active; end
    def state
      return nil unless T.cleared? && $bag.has?(T::CRYSTAL)
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if (0..4).include?(n)
    end
    def set(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def po_asked?; state && state>=3; end
    def sharpedo_registered?; state==4 && $bag.has?(PAGER); end
    def owns?(key)
      *args,sprite=ACTORS.fetch(key)
      e=X.actor(*args)
      e && e.character_name==sprite && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01PoTownRequest.#{key}"],[]])
    end
    def reveal
      m=$game_map
      return unless m && m.map_id==6067 && [m.width,m.height]==[50,42] &&
        state==0 && $game_player && (33..42).cover?($game_player.x) && (17..24).cover?($game_player.y) &&
        !$game_temp.player_transferring && !pbMapInterpreterRunning?
      return unless CAST.all? { |id| m.events[id] && m.events[id].id==id }
      CAST.each { |id| $game_self_switches[[6067,id,"B"]]=true }
      m.need_refresh=true
      set(1)
      say("Plumeria: Você não cansa de derrotar meus recrutas? Agora luta comigo.")
      say("Hau: Eu e Acerola seguramos os outros. Vai lá!")
      @outcome=:confrontation
    end
    def plumeria; @outcome=fight; end
    def fight
      armed=false
      return :blocked unless state==1 && owns?(:plumeria) && !active? && !$DEBUG &&
        !$PokemonGlobal.partner && $player.able_party.any? && $game_temp.battle_rules.empty? &&
        !BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless B.prepare_catalog!
      party=ROSTER.map { |p| W.build(p) }
      return :missing_catalog if party.any?(&:nil?)
      return :declined unless ask("Batalhar com Plumeria?")
      npc=NPCTrainer.new("Plumeria",TYPE,0)
      npc.party=party
      npc.lose_text="Você não para de me surpreender."
      armed=@active=true
      witness=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| witness=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(npc)
      A.need(witness==[d,true] && state==1 && owns?(:plumeria),"Plumeria native result lacks owning yard actor")
      return :retry if d==2
      A.need(d==1,"Plumeria did not lose on Route 15")
      set(2)
      CAST.each { |id| $game_self_switches[[6067,id,"A"]]=true }
      $game_self_switches[[6103,8,"B"]]=true
      $game_map.need_refresh=true
      say("Plumeria: Quer o Pokémon que levamos? Venha a Po Town, sem reforços.")
      say("Acerola: Vou ver como estão as crianças.")
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
    def child
      @outcome=:blocked
      return unless state && state>=2 && owns?(:child)
      return @outcome=:already_asked if po_asked?
      say("Criança: A Team Skull levou meu Yungoos. Por favor, traga ele de volta!")
      say("Hau: Procure o homem de quimono preto e branco na praia da Rota 15. Ele pode mostrar o caminho.")
      set(3)
      $game_self_switches[[6024,3,"B"]]=true
      @outcome=:requested
    end
    def grimsley
      @outcome=:blocked
      return unless po_asked? && owns?(:grimsley) && $bag.has?(PAGER)
      return @outcome=:already_registered if sharpedo_registered?
      answer=toss
      return @outcome=:declined unless (0..2).include?(answer)
      say("Grimsley: O resultado da moeda não muda nada. O importante é tomar sua própria decisão.")
      set(4)
      say("Grimsley: Registrei Sharpedo Jet. No mar, acelere para romper rochas quebráveis.")
      @outcome=:registered
    end
    def install!
      EventHandlers.add(:on_player_step_taken_can_transfer,STEP,proc { |handled| reveal unless handled[0] })
      true
    end
  end
end
