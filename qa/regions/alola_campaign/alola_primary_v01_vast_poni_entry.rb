# frozen_string_literal: true
require_relative "alola_primary_v01_poni_skull_gate"
module BlueAlolaV01VastPoniEntry
  G=BlueAlolaV01PoniSkullGate
  M=BlueAlolaV01AetherMansion
  X=G::X
  L=G::L
  A=G::A
  INV=G::INV
  FIELD=:@blue_alola_v01_vast_poni_intro
  HOOK=:blue_alola_v01_vast_poni_recon
  GIFT=:MAXREVIVE
  FOE=M::FOE.dup.tap { |r| r[2]=49 }.freeze
  PORTS={
    in_canyon:[6075,10,[28,1],[28,2],8,"Ancient Poni para Vast Poni Canyon",[0,6079,11,40,8,0]],
    out_canyon:[6079,1,[11,41],[11,40],2,"Vast Poni Canyon para Ancient Poni",[0,6075,28,2,2,0]],
  }.freeze
  ACTORS={
    hapu:[2,[12,38],[12,39],"Hapu na entrada de Vast Poni Canyon","NPC_USUM_HAPU"],
    recon:[3,[12,34],[12,35],"Ultra Recon no início do cânion","AlolaV01KukuiKanto"],
    lillie:[4,[15,28],[15,29],"Lillie antes da primeira caverna","AlolaV01LillieKanto"],
  }.freeze
  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(text); pbMessage(text.dup); end
    def ready?; G.canyon_ready? && File.file?("Data/Map6079.rxdata") && M.challenger; end
    def state
      return nil unless ready?
      v=$PokemonGlobal.instance_variable_get(FIELD) || 0
      v if [0,1,2,3,4].include?(v)
    end
    def put(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def cave_ready?; state && state>=3; end
    def cross?(key)
      return false unless ready? && !$PokemonGlobal.surfing
      mid,i,at,st,face,label,dest=PORTS.fetch(key)
      e=X.actor(mid,[52,43],i,at,st,face,"Alola V01: "+label)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01VastPoniEntry.cross?(:#{key})"],dest,[],[]])
    end
    def owns?(key)
      i,at,st,label,art=ACTORS.fetch(key)
      e=X.actor(6079,[52,43],i,at,st,8,"Alola V01: "+label)
      e && e.character_name==art && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01VastPoniEntry.#{key}"],[]])
    end
    def hapu
      @outcome=:blocked
      n=state
      return unless n && owns?(:hapu)
      return @outcome=:already_guided if n>=1
      say("Hapu: Atravessem o cânion até o altar. Há pontes, cavernas e caminhos em alturas diferentes.")
      put(1)
      @outcome=:guided
    end
    def recon
      armed=false
      @outcome=:blocked
      n=state
      return unless n && n>=1 && owns?(:recon)
      return @outcome=:already_won if n>=2
      return @outcome=:unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      p=M::W.build(FOE)
      return @outcome=:missing_catalog unless p && M::R.register_type
      tr=NPCTrainer.new(M.challenger,M::TYPE,0)
      tr.party=[p]
      tr.lose_text="Contamos com vocês para impedir Necrozma."
      say("#{M.challenger}: Depois do que Lusamine fez, precisamos confiar em vocês. Mostrem que podem proteger a luz de Alola.")
      @active=armed=true
      stamp=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| stamp=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(tr)
      A.need(stamp==[d,true] && state==1 && owns?(:recon),"Vast Poni Recon battle lost the real actor")
      return @outcome=:retry if d==2
      A.need(d==1,"Vast Poni Recon did not end in a real win")
      put(2)
      @outcome=:won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
    def lillie
      @outcome=:blocked
      n=state
      return unless n && n>=2 && owns?(:lillie)
      return @outcome=:already_given if n==4
      if n==2
        $player.party.each(&:heal)
        say("Lillie: Antes de entrar na caverna, deixe que eu cuide dos seus Pokémon.")
        put(3)
      end
      return @outcome=:missing_catalog unless GameData::Item.exists?(GIFT)
      before=INV.inventory
      unless $bag.can_add?(GIFT,1) && pbReceiveItem(GIFT,1)
        A.need(INV.inventory==before,"Lillie lost the spare Max Revive in a full bag")
        return @outcome=:bag_full
      end
      A.need(INV.inventory==before.merge(GIFT=>before.fetch(GIFT,0)+1),"Lillie's canyon Max Revive duplicated")
      put(4)
      @outcome=:given
    end
  end
end
