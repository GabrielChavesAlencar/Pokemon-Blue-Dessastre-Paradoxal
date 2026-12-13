# frozen_string_literal: true
require_relative "alola_primary_v01_lush_forage"
require_relative "alola_primary_v01_owned_wild"

module BlueAlolaV01LushTotem
  F=BlueAlolaV01LushForage
  W=BlueAlolaV01OwnedWild
  P=F::P
  A=F::A
  INV=F::INV
  RECEIPT=:@blue_alola_v01_mallow_fights
  GIFT=:@blue_alola_v01_mallow_reward
  LAB=:@blue_alola_v01_kukui_dimensional_intro
  CRYSTAL=:GRASSIUMZ
  BALL=:NESTBALL
  TM=:ALOLA_USUM_TM67_SMART_STRIKE
  ROSTER={
    mago_fomantis:[:FOMANTIS,0,17,2,:LEAFGUARD,[:RAZORLEAF,:LEAFAGE,:FURYCUTTER,:GROWTH],nil],
    honey_comfey:[:COMFEY,0,21,2,:FLOWERVEIL,[:VINEWHIP,:DRAININGKISS,:SWEETKISS,:LEECHSEED],nil],
    honey_fomantis:[:FOMANTIS,0,21,2,:LEAFGUARD,[:RAZORLEAF,:FURYCUTTER,:INGRAIN,:GROWTH],nil],
    root_sudowoodo:[:SUDOWOODO,0,24,2,:STURDY,[:ROCKTHROW,:ROCKTOMB,:WOODHAMMER,:FLAIL],nil],
    totem:[:LURANTIS,0,24,1,:LEAFGUARD,[:LOWSWEEP,:XSCISSOR,:SOLARBLADE,:SYNTHESIS],:POWERHERB]
  }.freeze
  ALLIES=[
    {species: :KECLEON,form:0,level:22,ability: :COLORCHANGE,moves:[:SUNNYDAY,:ANCIENTPOWER,:DIZZYPUNCH,:SCREECH]},
    {species: :COMFEY,form:0,level:22,ability: :FLOWERVEIL,moves:[:SUNNYDAY,:FLORALHEALING,:FLOWERSHIELD,:MAGICALLEAF]}
  ].freeze

  class << self
    attr_reader :outcome
    def say(line); F.say(line); end

    def prepare_catalog!
      return false unless F.prepare_catalog! && GameData::Move.exists?(:SMARTSTRIKE) &&
        (base=GameData::Item.try_get(:TM67))
      unless GameData::Item.exists?(TM)
        GameData::Item.register(id:TM,real_name:"TM67 (Alola)",real_name_plural:"TMs67 (Alola)",
          pocket:base.pocket,price:0,sell_price:0,field_use:3,consumable:false,show_quantity:false,
          move: :SMARTSTRIKE,real_description:"Ensina Smart Strike. Máquina regional recebida de Kukui.")
      end
      item=GameData::Item.get(TM)
      item.is_TM? && item.move==:SMARTSTRIKE && GameData::Item.get(:TM67).equal?(base)
    end

    def queue
      row=F.state
      (row[:picks].select { |key| ROSTER.key?(key) }+[:totem]).freeze if row && row[:cooking]
    end

    def state
      pending=queue
      return nil unless pending
      done=$PokemonGlobal.instance_variable_get(RECEIPT) || []
      done if done.is_a?(Array) && pending.take(done.length)==done
    end
    def trial_complete?
      state && state==queue && $PokemonGlobal.instance_variable_get(GIFT)==[CRYSTAL,BALL,10]
    end
    def lab_requested?
      trial_complete? && [1,2].include?($PokemonGlobal.instance_variable_get(LAB))
    end

    def handover
      finished=state
      return :blocked unless finished && P.owns?(:mallow)
      if finished==queue
        return award
      end
      key=queue.fetch(finished.length)
      if key==:totem
        say("O aroma chamou o Pokémon Totem Lurantis!")
      else
        say("Um Pokémon veio atrás do ingrediente que você coletou.")
      end
      opts=key==:totem ? {aura:[:SPEED,2],allies:ALLIES} : {}
      outcome=W.play(key,ROSTER.fetch(key),owner: -> { P.owns?(:mallow) && state==finished },**opts)
      return outcome unless outcome==:won
      $PokemonGlobal.instance_variable_set(RECEIPT,(finished+[key]).freeze)
      if key==:totem
        say("Mallow: Você venceu o Totem! Venha receber a recompensa da prova.")
      else
        say("Mallow: Resolvido! Podemos continuar com a receita.")
      end
      :won
    end

    def supply(parcel)
      old=INV.inventory
      return false unless parcel.all? { |i,n| $bag.can_add?(i,n) }
      want=old.merge(parcel) { |_i,a,b| a+b }
      return true if parcel.all? { |i,n| $bag.add(i,n) } && INV.inventory==want
      after=INV.inventory
      parcel.each_key do |i|
        delta=after.fetch(i,0)-old.fetch(i,0)
        $bag.remove(i,delta) if delta>0
      end
      A.need(INV.inventory==old,"Mallow/Kukui reward broke bag rollback")
      false
    end

    def award
      return :already_awarded if trial_complete?
      return :missing_catalog unless GameData::Item.exists?(CRYSTAL) && GameData::Item.exists?(BALL) &&
        GameData::Item.get(CRYSTAL).has_flag?("ZCrystal")
      parcel={BALL=>10}
      parcel[CRYSTAL]=1 if INV.inventory.fetch(CRYSTAL,0)==0
      unless supply(parcel)
        say("Mallow: Abra espaço na bolsa e depois fale comigo novamente.")
        return :bag_full
      end
      $PokemonGlobal.instance_variable_set(GIFT,[CRYSTAL,BALL,10].freeze)
      say("Mallow: Aqui estão o Grassium Z e dez Nest Balls. A prova de Akala está concluída!")
      :awarded
    end

    def kukui
      @outcome=:blocked
      return unless trial_complete?
      e=P::X.actor(6048,[72,52],16,[18,49],[17,49],6,"Alola V01: Kukui após o Totem")
      return unless e && e.character_name=="AlolaV01KukuiKanto" &&
        P::L.exact_commands?(e.list,[355,0],[["BlueAlolaV01LushTotem.kukui"],[]])
      if !lab_requested?
        say("Kukui: Você terminou as provas daqui. Me encontre no Laboratório de Pesquisa Dimensional, em Heahea.")
        $PokemonGlobal.instance_variable_set(LAB,1)
      end
      return @outcome=:already_given if $PokemonGlobal.instance_variable_get(LAB)==2
      return @outcome=:missing_catalog unless prepare_catalog!
      return @outcome=:bag_full unless INV.inventory.fetch(TM,0)>0 || supply({TM=>1})
      $PokemonGlobal.instance_variable_set(LAB,2)
      say("Kukui: Este é o TM67 de Alola, Smart Strike. Depois do laboratório, procure Olivia.")
      @outcome=:given
    end
  end
end
