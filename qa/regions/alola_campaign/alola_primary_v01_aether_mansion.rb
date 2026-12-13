# frozen_string_literal: true
require_relative "alola_primary_v01_aether_guzma"
require_relative "alola_primary_v01_seaward_rescue"
module BlueAlolaV01AetherMansion
  B=BlueAlolaV01AetherGuzma
  R=BlueAlolaV01SeawardRescue
  X=B::X
  L=B::L
  A=B::A
  W=B::W
  FIELD=:@blue_alola_v01_aether_mansion_recon
  HOOK=:blue_alola_v01_aether_mansion_recon_end
  TYPE=R::TYPE
  FOE=[:POIPOLE,0,47,2,:BEASTBOOST,[:NASTYPLOT,:POISONJAB,:TOXIC,:FELLSTINGER],nil].freeze
  PORTS={
    into_foyer:[6091,[52,43],9,[26,10],[26,11],8,"Jardins para mansão de Lusamine",[0,6106,12,17,8,0]],
    into_garden:[6106,[24,20],1,[12,18],[12,17],2,"Mansão de Lusamine para jardins",[0,6091,26,11,2,0]],
    into_chamber:[6106,[24,20],2,[12,8],[12,9],8,"Vestíbulo para câmara de Lusamine",[0,6107,14,17,8,0]],
    into_lobby:[6107,[28,20],1,[14,18],[14,17],2,"Câmara para vestíbulo da mansão",[0,6106,12,9,2,0]],
  }.freeze

  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(line); pbMessage(line.dup); end
    def edition
      state=R::M.state
      state && state["edition"]
    end
    def challenger; (R::CAST[edition] || []).first; end
    def ready?; B.admitted? && challenger && [6106,6107].all? { |i| File.file?("Data/Map#{i}.rxdata") }; end
    def won?; ready? && $PokemonGlobal.instance_variable_get(FIELD)==edition; end
    def cross?(key)
      return false unless ready? && !$PokemonGlobal.surfing
      return false if [:into_chamber,:into_lobby].include?(key) && !won?
      mid,shape,id,xy,at,face,label,dest=PORTS.fetch(key)
      e=X.actor(mid,shape,id,xy,at,face,"Alola V01: "+label)
      e && e.character_name.empty? && e.opacity==0 && L.exact_commands?(e.list,[111,201,412,0],
        [[12,"BlueAlolaV01AetherMansion.cross?(:#{key})"],dest,[],[]])
    end
    def owns?
      e=X.actor(6106,[24,20],3,[12,11],[12,12],8,"Alola V01: Recon na mansão de Lusamine")
      e && e.character_name=="AlolaV01KukuiKanto" &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherMansion.recon"],[]])
    end
    def recon
      armed=false
      @outcome=:blocked
      return unless ready? && !won? && owns?
      return @outcome=:unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      p=W.build(FOE)
      return @outcome=:missing_catalog unless p && R.register_type
      enemy=NPCTrainer.new(challenger,TYPE,0)
      enemy.party=[p]
      enemy.lose_text="Vejo que vocês podem fazer mais do que pensávamos."
      say("#{challenger}: Deixem Necrozma conosco. Mostrem-me por que eu deveria confiar em vocês.")
      @active=armed=true
      stamp=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| stamp=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(enemy)
      A.need(stamp==[d,true] && !won? && owns?,"Mansion Recon did not return to its owned guard")
      return @outcome=:retry if d==2
      A.need(d==1,"Mansion Recon victory not confirmed by engine")
      $PokemonGlobal.instance_variable_set(FIELD,edition)
      $game_self_switches[[6106,3,"A"]]=true
      $game_map.need_refresh=true
      say("#{challenger}: Agora vocês podem falar com Lusamine.")
      @outcome=:won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
  end
end
