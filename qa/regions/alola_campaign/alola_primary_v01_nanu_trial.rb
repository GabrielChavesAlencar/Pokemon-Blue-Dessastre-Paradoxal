# frozen_string_literal: true
require_relative "alola_primary_v01_aether_gladion"
require_relative "alola_primary_v01_charizard_glide"
module BlueAlolaV01NanuGrandTrial
  P=BlueAlolaV01AetherHouseGladion
  W=BlueAlolaV01OwnedWild
  X=P::X
  L=P::L
  A=P::A
  INV=P::INV
  TYPE=:ALOLAN_USUM_NANU
  RING=:ZRING
  Z=:DARKINIUMZ
  FIELD=:@blue_alola_v01_nanu_ulaula_grand_trial
  HOOK=:blue_alola_v01_nanu_grand_trial_end
  ENTER=:blue_alola_v01_nanu_malie_arrive
  TEAM=[
    [:SABLEYE,0,43,1,:KEENEYE,[:POWERGEM,:SHADOWBALL,:FAKEOUT],nil],
    [:KROKOROK,0,43,0,:INTIMIDATE,[:CRUNCH,:ASSURANCE,:SWAGGER,:EARTHQUAKE],nil],
    [:PERSIAN,1,44,1,:FURCOAT,[:POWERGEM,:FAKEOUT,:DARKPULSE],Z],
  ].freeze
  ACTORS={
    nanu:[6006,[94,52],8,[81,46],[81,47],8,"Nanu grande prova em Malie","NPC_USUM_Nanu"],
    gladion:[6006,[94,52],9,[85,47],[85,48],8,"Gladion prepara retorno a Aether Paradise","AlolaV01SkullGrunt"],
  }.freeze
  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def state
      return nil unless P.grand_trial_requested?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if (0..3).include?(n)
    end
    def set(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def stamp; :ulaula if state && state>=2; end
    def rescue_ferry_ready?; state==3 && $bag.has?(Z); end
    def owns?(key)
      *args,sprite=ACTORS.fetch(key)
      e=X.actor(*args)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01NanuGrandTrial.#{key}"],[]])
    end
    def reveal
      m=$game_map
      return unless state && m && m.map_id==6006 && [m.width,m.height]==[94,52] && m.events[8] && m.events[9]
      $game_self_switches[[6006,8,"B"]]=true
      $game_self_switches[[6006,9,"B"]]=true if state>=2
      m.need_refresh=true
    end
    def nanu
      n=state
      @outcome=:blocked
      return unless n && owns?(:nanu)
      @outcome=case n
               when 0 then fight
               when 1 then award
               else :already_awarded
               end
    end
    def fight
      armed=false
      return :unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GameData::Item.exists?(RING) && GameData::Item.get(RING).has_flag?("ZRing")
      unless GameData::TrainerType.exists?(TYPE)
        return :missing_catalog unless pbResolveBitmap("Graphics/Trainers/#{TYPE}")
        GameData::TrainerType.register(id:TYPE,real_name:"Kahuna",gender:0,base_money:160,skill_level:100)
      end
      roster=TEAM.map { |r| W.build(r) }
      return :missing_catalog if roster.any?(&:nil?)
      return :declined unless ask("Enfrentar Nanu na grande prova de Ula'ula?")
      n=NPCTrainer.new("Nanu",TYPE,0)
      n.party=roster
      n.items=[RING]
      n.lose_text="Você venceu meu desafio."
      armed=@active=true
      called=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| called=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(n)
      A.need(called==[d,true] && state==0 && owns?(:nanu),"Nanu battle lost the true Malie actor")
      return :retry if d==2
      A.need(d==1,"Nanu was not beaten at the Grand Trial")
      $player.party.each(&:heal)
      set(1)
      say("Nanu: Sua equipe lutou bem. Vou curá-la antes da próxima viagem.")
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
    def award
      return :missing_catalog unless GameData::Item.exists?(Z) && GameData::Item.get(Z).has_flag?("ZCrystal")
      before=INV.inventory
      unless $bag.has?(Z) || ($bag.can_add?(Z,1) && $bag.add(Z,1))
        A.need(INV.inventory==before,"Nanu changed unrelated items in a full bag")
        return :bag_full
      end
      A.need(INV.inventory==before.merge(Z=>[before.fetch(Z,0),1].max),"Nanu duplicated Darkinium Z")
      set(2)
      reveal
      say("Nanu: Este é o Darkinium Z. A grande prova de Ula'ula está registrada no seu passaporte.")
      say("Nanu: Com Dark Pulse e o Cristal Z, Persian usa Black Hole Eclipse.")
      :awarded
    end
    def gladion
      @outcome=:blocked
      return unless state && state>=2 && owns?(:gladion)
      if rescue_ferry_ready?
        if defined?(BlueAlolaV01AetherRescueDock) && BlueAlolaV01AetherRescueDock.ready_to_board?
          return @outcome=BlueAlolaV01AetherRescueDock.board
        end
        return @outcome=:already_requested
      end
      say("Gladion: Lillie e Nebby estão em Aether Paradise. Hau e eu vamos com você.")
      set(3)
      @outcome=:rescue_requested
    end
    def install!
      EventHandlers.add(:on_enter_map,ENTER,proc { reveal })
      reveal
      true
    end
  end
end
