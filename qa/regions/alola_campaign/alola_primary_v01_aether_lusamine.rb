# frozen_string_literal: true
require_relative "alola_primary_v01_aether_mansion"
module BlueAlolaV01AetherLusamine
  M=BlueAlolaV01AetherMansion
  A=M::A
  X=M::X
  L=M::L
  W=M::W
  FIELD=:@blue_alola_v01_aether_lusamine_climax
  HOOK=:blue_alola_v01_aether_lusamine_end
  TYPE=:ALOLAN_USUM_LUSAMINE
  ROWS={
    lillie:[2,[13,12],[13,13],"Lillie diante da câmara","AlolaV01LillieKanto","lillie"],
    lusamine:[3,[14,7],[14,8],"Lusamine na câmara","NPC_USUM_Lusamine","fight"],
    guzma:[4,[17,8],[17,9],"Guzma acompanha Lusamine","AlolaV01SkullGrunt","witness"],
    nebby:[5,[15,10],[15,11],"Nebby no cubo","AlolaV01Nebby","nebby"],
    recon:[6,[11,11],[11,12],"Aviso do Esquadrão Ultra na câmara","AlolaV01KukuiKanto","afterword"],
  }.freeze
  TEAM=[
    [:CLEFABLE,0,47,1,:MAGICGUARD,[:MOONBLAST,:CHARM,:PSYCHIC,:HYPERVOICE],nil],
    [:LILLIGANT,0,47,1,:OWNTEMPO,[:PETALDANCE,:TEETERDANCE,:STUNSPORE],nil],
    [:LOPUNNY,0,47,1,:CUTECHARM,[:DIZZYPUNCH,:THUNDERPUNCH,:ICEPUNCH,:FIREPUNCH],nil],
    [:MILOTIC,0,47,1,:MARVELSCALE,[:HYDROPUMP,:ICYWIND,:FLAIL,:DRAGONPULSE],nil],
    [:BEWEAR,0,47,1,:FLUFFY,[:ZENHEADBUTT,:DRAINPUNCH,:TAKEDOWN,:DUALCHOP],nil],
  ].freeze

  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(line); pbMessage(line.dup); end
    def state
      return nil unless M.won?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if [0,1,2,3].include?(n)
    end
    def put(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def cosmoem?; state && state>=2; end
    def poniready?; state==3; end
    def owns?(key)
      id,tile,stand,label,sprite,action=ROWS.fetch(key)
      sprite="Followers/COSMOEM" if key==:nebby && cosmoem?
      e=X.actor(6107,[28,20],id,tile,stand,8,"Alola V01: "+label)
      e && e.character_name==sprite && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherLusamine.#{action}"],[]])
    end
    def lillie
      @outcome=:blocked
      n=state
      return unless n && owns?(:lillie)
      if n==0
        say("Lillie: Nebby não é uma ferramenta. Se o forçar a abrir outra passagem, pode machucá-lo!")
        say("Lusamine: Posso julgar por mim mesma. Venha mostrar a força que você encontrou em Alola.")
        put(1)
        return @outcome=:challenged
      end
      if n==3 && defined?(BlueAlolaV01AetherDepartPoni) && !BlueAlolaV01AetherDepartPoni.passed?(:rested)
        return @outcome=BlueAlolaV01AetherDepartPoni.rest
      end
      say(cosmoem? ? "Lillie: Eu vou cuidar de você, Nebby." : "Lillie: Por favor, ajude Nebby.")
      @outcome=:spoken
    end
    def witness
      say("Guzma: O que eu tenho de fazer aqui já está decidido.") if state==1 && owns?(:guzma)
    end
    def nebby
      @outcome=:blocked
      return unless state && owns?(:nebby)
      say(cosmoem? ? "Nebby agora é um Cosmoem. Está quieto, mas continua junto de Lillie." : "O cubo que guarda Nebby vibra.")
      @outcome=cosmoem? ? :cosmoem : :cosmog
    end
    def available_art?
      %w[NPC_USUM_Lusamine Followers/COSMOEM].all? { |a| pbResolveBitmap("Graphics/Characters/#{a}") } &&
        pbResolveBitmap("Graphics/Trainers/#{TYPE}")
    end
    def fight
      armed=false
      @outcome=:blocked
      return unless state==1 && owns?(:lusamine)
      return @outcome=:unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      party=TEAM.map { |s| W.build(s) }
      return @outcome=:missing_catalog unless !party.any?(&:nil?) && available_art?
      unless GameData::TrainerType.exists?(TYPE)
        GameData::TrainerType.register(id:TYPE,real_name:"Presidente da Fundação Aether",gender:1,base_money:240,skill_level:100)
      end
      trainer=NPCTrainer.new("Lusamine",TYPE,0)
      trainer.party=party
      trainer.lose_text="Você e seus Pokémon encontraram uma força impressionante."
      say("Lusamine: Quero enfrentar o que está ameaçando Alola. Você vai tentar me impedir?")
      @active=armed=true
      verdict=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| verdict=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(trainer)
      A.need(verdict==[d,true] && state==1 && owns?(:lusamine),"Lusamine battle lost its chamber witness")
      return @outcome=:retry if d==2
      A.need(d==1,"mansion requires an actual victory against Lusamine")
      say("O cubo se abre. Nebby usa toda a energia para rasgar o ar.")
      say("Guzma: Vou com você, Lusamine!")
      pbFadeOutIn do
        [3,4,5].each { |i| $game_self_switches[[6107,i,"A"]]=true }
        $game_self_switches[[6107,6,"B"]]=true
        put(2)
        $game_map.refresh
      end
      say("A passagem se fecha atrás de Lusamine e Guzma. No cubo, Nebby mudou de forma.")
      say("Lillie: Nebby... você virou um Cosmoem!")
      @outcome=:won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
    def afterword
      @outcome=:blocked
      n=state
      return unless n && n>=2 && owns?(:recon)
      return @outcome=:already_explained if n==3
      hero=M.edition=="ULTRA_MOON" ? "Lunala" : "Solgaleo"
      say("#{M.challenger}: Necrozma está na Ultra Megalópolis. Para chegar lá, vocês precisam do poder de #{hero}.")
      say("Lillie: Então vamos encontrar um caminho. Antes, precisamos passar a noite aqui com Nebby.")
      put(3)
      @outcome=:explained
    end
  end
end
