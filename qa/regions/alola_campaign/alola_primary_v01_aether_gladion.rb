# frozen_string_literal: true
require_relative "alola_primary_v01_shady_guzma"
require_relative "alola_primary_v01_sharpedo"
module BlueAlolaV01AetherHouseGladion
  P=BlueAlolaV01ShadyGuzma
  T=BlueAlolaV01Route5Story
  W=BlueAlolaV01OwnedWild
  X=P::X
  L=P::L
  A=P::A
  INV=P::INV
  TYPE=T::TYPE
  FIELD=:@blue_alola_v01_aether_gladion_return
  STEP=:blue_alola_v01_aether_gladion_step
  HOOK=:blue_alola_v01_aether_gladion_battle
  ACTORS={
    gladion:[6103,[26,35],9,[17,9],[17,10],8,"Gladion na volta a Aether House","AlolaV01SkullGrunt"],
    yungoos:[6103,[26,35],10,[10,10],[10,11],8,"Yungoos de volta à Aether House","Followers/YUNGOOS"],
    nanu:[6067,[50,42],8,[36,18],[36,19],8,"Nanu convida para a grande prova","NPC_USUM_Nanu"],
  }.freeze
  TEAM=[
    [:GOLBAT,0,42,0,:INNERFOCUS,[:ACROBATICS,:POISONFANG,:VENOSHOCK],nil],
    [:ZOROARK,0,42,0,:ILLUSION,[:SNARL,:HYPERVOICE],nil],
    [:TYPENULL,0,43,2,:BATTLEARMOR,[:PURSUIT,:CRUSHCLAW,:XSCISSOR],nil],
  ].freeze

  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def state
      return nil unless P.return_to_aether?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if (0..3).include?(n)
    end
    def set(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def grand_trial_requested?; state==3; end
    def owns?(k)
      *args,sprite=ACTORS.fetch(k)
      e=X.actor(*args)
      e && e.character_name==sprite && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherHouseGladion.#{k}"],[]])
    end
    def reunion
      m=$game_map
      return unless state==0 && $game_player && m && m.map_id==6103 && [m.width,m.height]==[26,35] &&
        (11..18).cover?($game_player.x) && (10..13).cover?($game_player.y) &&
        !$game_temp.player_transferring && !pbMapInterpreterRunning?
      return unless [9,10].all? { |i| m.events[i] && m.events[i].id==i }
      [9,10].each { |i| $game_self_switches[[6103,i,"B"]]=true }
      m.need_refresh=true
      set(1)
      say("Acerola: O Yungoos encontrou a criança. Vocês conseguiram trazê-lo para casa.")
      say("Hau: Mas era uma armadilha. Plumeria levou Lillie e Nebby enquanto estávamos fora.")
      say("Gladion: Nebby? Não dá para esperar. Precisamos ir atrás dos dois.")
      @outcome=:reunion
    end
    def team
      TEAM.map do |p|
        v=p.dup
        v[5]=v[5].map { |m| m==:PURSUIT && !GameData::Move.exists?(m) ? :PAYBACK : m }
        v
      end
    end
    def gladion; @outcome=battle; end
    def battle
      armed=false
      n=state
      return :blocked unless n && n>=1 && owns?(:gladion)
      return :already_won if n>=2
      return :unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless T.register_type
      foes=team.map { |p| W.build(p) }
      return :missing_catalog if foes.any?(&:nil?)
      return :declined unless ask("Enfrentar Gladion antes de procurar Lillie?")
      tr=NPCTrainer.new("Gladion",TYPE,0)
      tr.party=foes
      tr.lose_text="É isso que eu precisava saber."
      armed=@active=true
      seen=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| seen=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(tr)
      A.need(seen==[d,true] && state==1 && owns?(:gladion),"Gladion native battle lost Aether House proof")
      return :retry if d==2
      A.need(d==1,"Gladion was not beaten in the Aether House")
      set(2)
      $game_self_switches[[6067,8,"B"]]=true
      say("Gladion: Vamos encontrar Lillie e Nebby. Encontramos um caminho a partir de Malie.")
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
    def yungoos
      @outcome=:blocked
      return unless state && state>=1 && owns?(:yungoos)
      say("O Yungoos está tranquilo junto à criança.")
      @outcome=:safe
    end
    def nanu
      @outcome=:blocked
      return unless state && state>=2 && owns?(:nanu)
      return @outcome=:already_invited if grand_trial_requested?
      say("Nanu: Sou o kahuna de Ula'ula. Encontre-me em Malie City para sua grande prova.")
      set(3)
      @outcome=:invited
    end
    def install!
      EventHandlers.add(:on_player_step_taken_can_transfer,STEP,proc { |handled| reunion unless handled[0] })
      true
    end
  end
end
