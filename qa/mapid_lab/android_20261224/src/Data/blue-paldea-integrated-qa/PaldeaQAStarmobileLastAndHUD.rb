# Isolated clone-only presentation/entry policy; native HP, moves and prizes unchanged.
module PaldeaQAStarmobileLastAndHUD
  OBSERVED={
    "Data/QA02Scripts.rxdata"=>["5fa62c6b33719c949201483dfda3ca7f55baa34cd6866213f2466b4d518bfb80",24_000_000].freeze,
    "Data/PluginScripts.rxdata"=>["f26052741aae78f33ad953350d644d606f1093fdc77417c0899d84a694ec901d",24_000_000].freeze,
    "Data/blue-paldea-integrated-qa/PaldeaQAStarmobileBoss.rb"=>["0afc736b0357a4a05b4173ecc53e5a980b1b7abdccd44b44e6bccb49c5da834a",150_000].freeze
  }.freeze
  def self.signed(pokemon)
    return nil unless pokemon && BlueKalosAndroidBoot.owned?
    PaldeaQAStarmobileBoss.model(pokemon)
  end
  module ReserveLast
    def pbCanSwitchIn?(idx_battler, idx_party, *args, **kw)
      if idx_battler.is_a?(Integer) && idx_battler.positive? && idx_battler.odd? &&
         idx_party.is_a?(Integer) && idx_party>=0 && BlueKalosAndroidBoot.owned? &&
         Thread.current[PaldeaQAStarmobileBoss::ACTIVE]
        party=pbParty(idx_battler)
        target=party && party[idx_party]
        if PaldeaQAStarmobileLastAndHUD.signed(target) &&
           party.each_with_index.any?{|pk,i|pk && !pk.equal?(target) && pbIsOwner?(idx_battler,i) && !pk.egg? && !pk.fainted?}
          unless @paldea_qa_starmobile_reserved.equal?(target)
            @paldea_qa_starmobile_reserved=target
            Paldea02.note("PALDEA_QA_STARMOBILE_RESERVED idx=#{idx_party}")
          end
          return false
        end
      end
      super
    end
  end
  module NativeHP
    def paldea_qa_restore_starmobile_hp(indices=nil)
      return unless @battle && @sprites && BlueKalosAndroidBoot.owned? &&
        Thread.current[PaldeaQAStarmobileBoss::ACTIVE]
      @battle.battlers.each do |battler|
        next unless battler && battler.index.odd? && (!indices || indices.include?(battler.index)) && !battler.fainted?
        row=PaldeaQAStarmobileLastAndHUD.signed(battler.pokemon)
        next unless row
        actor=@sprites["pokemon_#{battler.index}"]
        paldea_qa_center_starmobile_entry(battler,actor,row)
        box=@sprites["dataBox_#{battler.index}"]
        next unless box && !box.disposed? && box.battler.equal?(battler)
        prev_visible=box.visible
        prev_opacity=box.opacity
        # Use the engine's own data box and live battler HP, not a static/fake bar.
        box.visible=true
        box.opacity=255
        box.update_positions
        box.refresh
        key=[battler.pokemon.object_id,battler.hp,battler.totalhp]
        if @paldea_last_hud_key!=key
          @paldea_last_hud_key=key
          Paldea02.note("PALDEA_QA_STARMOBILE_HP_UI #{row[0]} #{battler.hp}/#{battler.totalhp} visible=#{box.visible} opacity=#{box.opacity} prev=#{prev_visible}/#{prev_opacity}")
        end
      end
    end
    def paldea_qa_center_starmobile_entry(battler, actor, row)
      return unless actor.is_a?(Battle::Scene::BattlerSprite) && !actor.disposed? &&
        actor.instance_variable_get(:@pkmn).equal?(battler.pokemon)
      @paldea_qa_starmobile_entrants||={}
      return if @paldea_qa_starmobile_entrants[battler.index].equal?(battler.pokemon)
      frame=actor.bitmap
      return unless frame && !frame.disposed? && frame.width==192 && frame.height==134
      origin=Battle::Scene.pbBattlerPosition(battler.index,@battle.pbSideSize(battler.index))
      return unless origin.is_a?(Array) && origin.length>=2 &&
        origin.first(2).all?{|v|v.is_a?(Numeric)}
      from=[actor.x,actor.y,actor.visible,actor.opacity]
      # Animated Battle Sprites reuses a slot after faint. Keep the loaded
      # animation frames, but reset the old slot transform to the true platform.
      actor.vanishMode=0
      actor.ox=frame.width/2
      actor.oy=frame.height
      actor.src_rect.set(0,0,frame.width,frame.height)
      actor.zoom_x=actor.zoom_y=1.0
      actor.angle=0
      actor.mirror=false
      actor.x=origin[0]
      actor.y=origin[1]
      actor.opacity=255
      actor.visible=true
      @paldea_qa_starmobile_entrants[battler.index]=battler.pokemon
      Paldea02.note("PALDEA_QA_STARMOBILE_ENTRY #{row[0]} from=#{from.join(',')} xy=#{actor.x},#{actor.y} frame=#{frame.width}x#{frame.height}")
    end
    def pbSendOutBattlers(send_out, *args, **kw)
      result=super
      paldea_qa_restore_starmobile_hp(send_out.map{|entry|entry[0]})
      result
    end
    def pbToggleDataboxes(toggle=false, *args, **kw)
      result=super
      paldea_qa_restore_starmobile_hp if toggle.equal?(true)
      result
    end
    def pbShowWindow(kind, *args, **kw)
      result=super
      if [Battle::Scene::COMMAND_BOX,Battle::Scene::FIGHT_BOX,Battle::Scene::TARGET_BOX].include?(kind)
        paldea_qa_restore_starmobile_hp
      end
      result
    end
  end
  def self.bind!
    return false unless BlueKalosAndroidBoot.owned?
    return true if Battle.ancestors.include?(ReserveLast) && Battle::Scene.ancestors.include?(NativeHP)
    raise "Starmobile order/HP methods unavailable" unless
      Battle.method_defined?(:pbCanSwitchIn?) && Battle.method_defined?(:pbIsOwner?) &&
      Battle::Scene.method_defined?(:pbSendOutBattlers) && Battle::Scene.method_defined?(:pbShowWindow) &&
      Battle::Scene.method_defined?(:pbToggleDataboxes) &&
      Battle::Scene::PokemonDataBox.method_defined?(:update_positions) &&
      Battle::Scene::BattlerSprite.method_defined?(:vanishMode=) && Battle::Scene.respond_to?(:pbBattlerPosition)
    OBSERVED.each do |name,(pin,limit)|
      PaldeaAndroidDisposableProfile.verify!(name,pin,BlueMapIDKalosStartSeal.crypto,limit)
    end
    Battle.prepend(ReserveLast) unless Battle.ancestors.include?(ReserveLast)
    Battle::Scene.prepend(NativeHP) unless Battle::Scene.ancestors.include?(NativeHP)
    Paldea02.note("PALDEA_QA_STARMOBILE_LAST_HP_BOUND entry=2")
    true
  end
end
PaldeaQAStarmobileLastAndHUD.bind!
