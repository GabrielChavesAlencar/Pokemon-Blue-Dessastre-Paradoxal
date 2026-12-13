# frozen_string_literal: true
require_relative "alola_primary_v01_lush_corridor"

module BlueAlolaV01LushForage
  P=BlueAlolaV01LushCorridor
  X=P::X
  L=P::L
  A=P::A
  MAP=6048
  INV=P::INV
  BAG=:ALOLA_USUM_LUSH_FORAGE_BAG
  FIELD=:@blue_alola_v01_lush_forage
  GATES={
    into_berry:[3,[6,31],[7,31],4,"Alola V01: Central para área de Mago",[0,MAP,18,15,4,0],0],
    out_berry:[4,[19,15],[18,15],6,"Alola V01: Área de Mago para central",[0,MAP,7,31,6,0],0],
    into_honey:[5,[15,23],[15,24],8,"Alola V01: Central para área de mel",[0,MAP,36,16,8,0],1],
    out_honey:[6,[36,17],[36,16],2,"Alola V01: Área de mel para central",[0,MAP,15,24,2,0],1],
    into_root:[7,[32,33],[32,34],8,"Alola V01: Central para área de raízes",[0,MAP,41,30,6,0],2],
    out_root:[8,[40,30],[41,30],4,"Alola V01: Área de raízes para central",[0,MAP,32,34,2,0],2],
  }.freeze
  SITES={
    mago_clear:[9,[14,14],[14,15],0,"berrytree_MAGOBERRY","A árvore tem frutas sem marcas de mordida."],
    mago_fomantis:[10,[16,14],[16,15],0,"berrytree_MAGOBERRY","Há uma Fomantis perto desta árvore e marcas de mordida."],
    honey_clear:[11,[38,11],[38,12],1,"AlolaV01ItemBallKanto","Este arbusto tem poucas flores e não tem Pokémon à vista."],
    honey_comfey:[12,[40,11],[40,12],1,"AlolaV01ItemBallKanto","Este arbusto tem muitas flores, e um colar de flores se move lá dentro."],
    honey_fomantis:[13,[42,11],[42,12],1,"AlolaV01ItemBallKanto","Você vê movimentos de Fomantis entre as flores."],
    root_clear:[14,[46,28],[46,29],2,"AlolaV01ItemBallKanto","A árvore está imóvel. Tem uma raiz grossa aparente."],
    root_sudowoodo:[15,[48,28],[48,29],2,"object_SUDOWOODO","Esta árvore parece estar se balançando sozinha."],
  }.freeze
  INGREDIENTS=["Mago Berry","mel","Big Root"].freeze

  class << self
    attr_reader :outcome
    def say(text); P.say(text); end
    def ask(prompt); pbConfirmMessage(prompt); end

    def prepare_catalog!
      return false unless P.prepare_catalog! && GameData::Item.exists?(:TOWNMAP)
      unless GameData::Item.exists?(BAG)
        GameData::Item.register(id:BAG,real_name:"Bolsa de coleta",real_name_plural:"Bolsas de coleta",
          pocket:GameData::Item.get(:TOWNMAP).pocket,price:0,consumable:false,flags:["KeyItem"],
          real_description:"Bolsa para os ingredientes da prova de Mallow.")
      end
      GameData::Item.get(BAG).is_key_item?
    end

    def state
      ready=P.stage
      return nil unless ready && ready>=1
      row=$PokemonGlobal.instance_variable_get(FIELD)
      return {begun:false,picks:[].freeze,cooking:false}.freeze if row.nil?
      return nil unless row.is_a?(Hash) && row.keys.sort==[:begun,:cooking,:picks] && row[:begun]==true &&
        row[:picks].is_a?(Array) && row[:picks].length<=3 &&
        row[:picks].each_with_index.all? { |id,n| SITES[id] && SITES[id][3]==n } &&
        [true,false].include?(row[:cooking]) && (!row[:cooking] || row[:picks].length==3)
      row
    end

    def record(row,picks:row[:picks],cooking:row[:cooking])
      $PokemonGlobal.instance_variable_set(FIELD,{begun:true,picks:picks.dup.freeze,cooking:cooking}.freeze)
    end

    def crossing?(key)
      row=state
      return false unless row && row[:begun] && !$PokemonGlobal.surfing
      i,xy,stand,dir,name,params,num=GATES.fetch(key)
      return false unless row[:picks].length>=num
      e=X.actor(MAP,[72,52],i,xy,stand,dir,name)
      e && e.character_name.empty? && e.opacity==0 &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01LushForage.#{key}?"],params,[],[]])
    end
    def into_berry?; crossing?(:into_berry); end
    def out_berry?; crossing?(:out_berry); end
    def into_honey?; crossing?(:into_honey); end
    def out_honey?; crossing?(:out_honey); end
    def into_root?; crossing?(:into_root); end
    def out_root?; crossing?(:out_root); end

    def mago_clear; gather(:mago_clear); end
    def mago_fomantis; gather(:mago_fomantis); end
    def honey_clear; gather(:honey_clear); end
    def honey_comfey; gather(:honey_comfey); end
    def honey_fomantis; gather(:honey_fomantis); end
    def root_clear; gather(:root_clear); end
    def root_sudowoodo; gather(:root_sudowoodo); end

    def gather(key)
      @outcome=:blocked
      row=state
      return unless row && row[:begun]
      i,xy,stand,num,sprite,clue=SITES.fetch(key)
      e=X.actor(MAP,[72,52],i,xy,stand,8,"Alola V01: Coleta #{key}")
      return unless e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01LushForage.#{key}"],[]])
      if row[:picks].length>num
        say("Já há #{INGREDIENTS[num]} na bolsa de coleta.")
        return @outcome=:already_picked
      end
      return unless row[:picks].length==num && !row[:cooking]
      say(clue)
      return @outcome=:declined unless ask("Colocar #{INGREDIENTS[num]} na bolsa de coleta?")
      record(row,picks:row[:picks]+[key])
      say(INGREDIENTS[num]+" entrou na bolsa de coleta.")
      @outcome=:picked
    end

    def meet_mallow
      @outcome=:blocked
      row=state
      return @outcome unless row && P.owns?(:mallow)
      unless row[:begun]
        say("Mallow: Preciso de Mago Berry, mel e Big Root, nessa ordem. Use esta bolsa de coleta.")
        say("Mallow: Observe quem mora perto de cada ingrediente. Não tire a comida de um Pokémon!")
        return @outcome=:declined unless ask("Começar a prova de Mallow?")
        return @outcome=:missing_catalog unless prepare_catalog!
        old=INV.inventory
        if old.fetch(BAG,0)==0 && !($bag.can_add?(BAG,1) && $bag.add(BAG,1))
          A.need(INV.inventory==old,"wrong Mallow bag change")
          return @outcome=:bag_full
        end
        record(row)
        return @outcome=:begun
      end
      if row[:picks].length<3
        say("Mallow: Agora precisamos de #{INGREDIENTS[row[:picks].length]}.")
        return @outcome=:collect_more
      end
      unless row[:cooking]
        return @outcome=:declined unless ask("Cozinhar com os três ingredientes?")
        say("Mallow começou a cozinhar o prato. O cheiro se espalhou pela floresta.")
        record(row,cooking:true)
        return @outcome=:cooking
      end
      if defined?(BlueAlolaV01LushTotem)
        @outcome=BlueAlolaV01LushTotem.handover
      else
        @outcome=:prepared
      end
    end
  end
end
