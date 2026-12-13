# frozen_string_literal: true
require_relative "alola_primary_v01_aether_rescue_dock"
module BlueAlolaV01AetherRescueFaba
  D=BlueAlolaV01AetherRescueDock
  A=D::A
  X=D::X
  L=D::L
  W=D::W
  INV=D::T::INV
  ENTER=:blue_alola_v01_aether_faba_1f_enter
  END_BATTLE=:blue_alola_v01_aether_faba_1f_end
  FIELD=:@blue_alola_v01_aether_faba_1f_win
  TYPE=:ALOLAN_USUM_AETHER_BRANCH_CHIEF
  ART=:ALOLAN_USUM_AETHER_FOUNDATION_EMPLOYEE_MAN
  TOXIC=:ALOLA_USUM_TM06_TOXIC
  TEAM=[[:HYPNO,0,43,0,:INSOMNIA,[:PSYCHIC,:HYPNOSIS,:DISABLE,:NIGHTMARE],nil]].freeze
  ITEMS={
    candy: [10,[14,4],[14,5],"Rare Candy das docas",:RARECANDY],
    x_sp_atk: [11,[4,20],[4,21],"X Sp. Atk das docas",:XSPATK],
    toxic: [12,[1,20],[1,21],"TM06 Toxic das docas",TOXIC],
  }.freeze
  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def hall?; $game_map && $game_map.map_id==6089 && [$game_map.width,$game_map.height]==[38,54]; end
    def won?; D.cleared? && $PokemonGlobal.instance_variable_get(FIELD)==true; end
    def labs_unlocked?; won?; end
    def say(text); pbMessage(text.dup); end
    def prepare_catalog!
      stock=GameData::Item.try_get(:TM06)
      return false unless stock && GameData::Move.exists?(:TOXIC) && GameData::Item.exists?(:RARECANDY) &&
        GameData::Item.exists?(:XSPATK)
      unless GameData::Item.exists?(TOXIC)
        GameData::Item.register(id:TOXIC,real_name:"TM06 (Alola)",real_name_plural:"TMs06 (Alola)",
          pocket:stock.pocket,price:0,sell_price:0,field_use:3,consumable:false,show_quantity:false,
          move: :TOXIC,real_description:"Ensina Toxic. Máquina regional das docas Aether.")
      end
      GameData::Item.get(TOXIC).is_TM? && GameData::Item.get(TOXIC).move==:TOXIC &&
        GameData::Item.get(:TM06).equal?(stock)
    end
    def reveal
      return unless D.embarked?
      if D.aboard_dock?
        ITEMS.each_value do |i,*|
          $game_self_switches[[6088,i,"B"]]=!$game_self_switches[[6088,i,"A"]]
        end
      elsif hall? && D.cleared?
        $game_self_switches[[6089,6,"B"]]=true unless won?
      else
        return
      end
      $game_map.need_refresh=true
    end
    def pickup(key)
      i,xy,stand,label,item=ITEMS.fetch(key)
      @outcome=:blocked
      return unless D.embarked? && prepare_catalog!
      e=X.actor(6088,[37,23],i,xy,stand,8,"Alola V01: "+label)
      return unless e && e.character_name=="Object ball" &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherRescueFaba.pickup(:#{key})"],[]])
      return @outcome=:already_taken if $game_self_switches[[6088,i,"A"]]
      before=INV.inventory
      unless $bag.can_add?(item,1) && pbItemBall(item,1)
        A.need(INV.inventory==before,"failed dock pickup changed the bag")
        return @outcome=:bag_full
      end
      A.need(INV.inventory==before.merge(item=>before.fetch(item,0)+1),"dock item duplicated")
      $game_self_switches[[6088,i,"A"]]=true
      reveal
      @outcome=:obtained
    end
    def owns_faba?
      e=X.actor(6089,[38,54],6,[19,20],[19,21],8,"Alola V01: Faba impede a busca em 1F")
      e && e.character_name=="NPC_USUM_Aether_Foundation_Employee_Man" &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherRescueFaba.faba"],[]])
    end
    def faba
      armed=false
      @outcome=:blocked
      return unless D.cleared? && !won? && owns_faba?
      return @outcome=:unavailable if @active || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      hypno=W.build(TEAM.first)
      return @outcome=:missing_catalog unless hypno
      return @outcome=:missing_catalog unless pbResolveBitmap("Graphics/Trainers/#{TYPE}")
      unless GameData::TrainerType.exists?(TYPE)
        GameData::TrainerType.register(id:TYPE,real_name:"Chefe da Fundação Aether",gender:0,base_money:120,skill_level:85)
      end
      say("Faba: Voltem imediatamente. Esta área é restrita!")
      t=NPCTrainer.new("Faba",TYPE,0)
      t.party=[hypno]
      t.lose_text="Procurem no subsolo, então."
      armed=@active=true
      result=nil
      EventHandlers.add(:on_end_battle,END_BATTLE,proc { |d,can_lose| result=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(t)
      A.need(result==[d,true] && !won? && owns_faba?,"Faba battle left its owned 1F actor")
      return @outcome=:retry if d==2
      A.need(d==1,"Faba did not lose the actual battle")
      $PokemonGlobal.instance_variable_set(FIELD,true)
      BlueAlolaV01AetherRescueLabs.refresh_hall if defined?(BlueAlolaV01AetherRescueLabs)
      $game_self_switches[[6089,6,"B"]]=false
      $game_map.need_refresh=true
      say("Faba: O elevador pode levá-los aos laboratórios do subsolo.")
      @outcome=:won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,END_BATTLE)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
    def install!
      return false unless prepare_catalog!
      EventHandlers.add(:on_enter_map,ENTER,proc { reveal })
      reveal
      true
    end
  end
end
