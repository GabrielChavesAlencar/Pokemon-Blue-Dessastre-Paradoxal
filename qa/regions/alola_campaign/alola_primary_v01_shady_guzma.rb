# frozen_string_literal: true
require_relative "alola_primary_v01_shady_roof"
module BlueAlolaV01ShadyGuzma
  P=BlueAlolaV01ShadyRoof
  A=P::A
  X=P::X
  L=P::L
  INV=P::INV
  W=BlueAlolaV01OwnedWild
  FIELD=:@blue_alola_v01_shady_guzma
  HOOK=:blue_alola_v01_shady_guzma_battle
  TYPE=:ALOLAN_USUM_GUZMA
  GIFT=:BUGINIUMZ
  TEAM=[
    [:GOLISOPOD,0,41,0,:EMERGENCYEXIT,[:SUCKERPUNCH,:RAZORSHELL,:FIRSTIMPRESSION],nil],
    [:MASQUERAIN,0,41,0,:INTIMIDATE,[:AIRSLASH,:BUGBUZZ,:ICYWIND],nil],
    [:PINSIR,0,41,0,:MOLDBREAKER,[:THROATCHOP,:STORMTHROW,:XSCISSOR],nil],
  ].freeze
  ACTORS={
    guzma:[6070,[34,67],12,[16,56],[16,57],8,"Guzma na Shady House","NPC_USUM_Guzma"],
    yungoos:[6070,[34,67],13,[20,55],[20,56],8,"Yungoos levado para Shady House","Followers/YUNGOOS"],
    chest:[6070,[34,67],14,[19,54],[19,55],8,"Baú de Buginium Z","object_PokeChest"],
    nanu:[6008,[52,43],3,[28,10],[28,11],8,"Nanu após o resgate de Yungoos","NPC_USUM_Nanu"],
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def active?; !!@active; end
    def state
      return nil unless P.lair_ready?
      d=$PokemonGlobal.instance_variable_get(FIELD)
      d={rescued:false,chest:false,nanu:false} if d.nil?
      d if d.is_a?(Hash) && d.keys.sort==%i[chest nanu rescued] && d.values.all? { |v| v==true || v==false } &&
        (d[:rescued] || (!d[:chest] && !d[:nanu]))
    end
    def set(key); $PokemonGlobal.instance_variable_set(FIELD,state.merge(key=>true)); end
    def rescued?; state && state[:rescued]; end
    def return_to_aether?; rescued? && state[:nanu]; end
    def owns?(key)
      *args,sprite=ACTORS.fetch(key)
      e=X.actor(*args)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01ShadyGuzma.#{key}"],[]])
    end
    def yungoos
      @outcome=:blocked
      return unless state && !rescued? && owns?(:yungoos)
      say("O Yungoos da criança está assustado. Guzma não vai deixá-lo sair.")
      @outcome=:waiting
    end
    def guzma; @outcome=battle; end
    def battle
      armed=false
      st=state
      return :blocked unless st && !st[:rescued] && owns?(:guzma) && !active? && !$DEBUG && !$PokemonGlobal.partner &&
        $player.able_party.any? && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless BlueAlolaV01MalieGuzma.register_type
      team=TEAM.map { |row| W.build(row) }
      return :missing_catalog if team.any?(&:nil?)
      say("Guzma: Veio resgatar o Yungoos? Primeiro vai ter de passar pelo chefe da Team Skull.")
      return :declined unless ask("Enfrentar Guzma na Shady House?")
      tr=NPCTrainer.new("Guzma",TYPE,0)
      tr.party=team
      tr.lose_text="Guzma, o que deu em você?!"
      armed=@active=true
      seen=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| seen=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(tr)
      A.need(seen==[d,true] && state==st && owns?(:guzma),"Guzma's Shady House battle lost native actor")
      return :retry if d==2
      A.need(d==1,"Guzma did not lose the Shady House battle")
      set(:rescued)
      [12,13].each { |id| $game_self_switches[[6070,id,"A"]]=true }
      $game_self_switches[[6008,3,"B"]]=true
      $game_map.need_refresh=true
      say("Guzma: Devolva o Yungoos. Um dia eu acerto as contas com você.")
      say("Yungoos correu para fora à procura da criança.")
      :rescued
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
    def chest
      @outcome=:blocked
      return unless rescued? && owns?(:chest)
      return @outcome=:already_taken if state[:chest]
      return @outcome=:missing_catalog unless GameData::Item.exists?(GIFT) && GameData::Item.get(GIFT).has_flag?("ZCrystal")
      old=INV.inventory
      return @outcome=:bag_full unless $bag.has?(GIFT) || ($bag.can_add?(GIFT,1) && $bag.add(GIFT,1))
      A.need(INV.inventory==old.merge(GIFT=>[old.fetch(GIFT,0),1].max),"Shady House Buginium duplicated")
      set(:chest)
      say("No baú, Guzma deixou um Buginium Z.")
      @outcome=:taken
    end
    def nanu
      @outcome=:blocked
      return unless rescued? && owns?(:nanu)
      return @outcome=:already_advised if return_to_aether?
      $player.party.each(&:heal)
      say("Nanu: O Yungoos está a salvo. Vou curar seus Pokémon.")
      say("Acerola: Obrigada, tio Nanu! Vou levar o Yungoos de volta à Aether House.")
      set(:nanu)
      @outcome=:advised
    end
  end
end
