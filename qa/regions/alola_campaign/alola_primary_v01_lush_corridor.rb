# frozen_string_literal: true
require_relative "alola_primary_v01_dividing_peak"

module BlueAlolaV01LushCorridor
  P=BlueAlolaV01DividingPeak
  X=P::X
  L=P::L
  A=BlueAlolaFirstHauPrimary
  INV=P::W::INV
  TM=:ALOLA_USUM_TM43_FLAME_CHARGE
  FACTS=:@blue_alola_v01_r8_colress
  PORTS={
    north_five:[6017,[52,39],2,[21,28],[20,28],6,"Alola V01: Rota 8 para norte da Rota 5",[0,6014,14,7,2,0]],
    into_eight:[6014,[44,40],5,[14,6],[14,7],8,"Alola V01: Norte da Rota 5 para Rota 8",[0,6017,20,28,4,0]],
    into_jungle:[6014,[44,40],6,[28,0],[28,1],8,"Alola V01: Rota 5 para Lush Jungle",[0,6048,16,50,8,0]],
    out_jungle:[6048,[72,52],1,[16,51],[16,50],2,"Alola V01: Lush Jungle para Rota 5",[0,6014,28,1,2,0]]
  }.freeze
  ACTORS={
    colress:[6017,[52,39],3,[41,10],[41,11],8,"Alola V01: Colress na Rota 8","NPC_USUM_Colress"],
    mallow:[6048,[72,52],2,[16,48],[16,49],8,"Alola V01: Mallow na entrada de Lush Jungle","AlolaV01LillieKanto"]
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def stage
      return nil unless P.state==3 && P::W.completed?
      row=$PokemonGlobal.instance_variable_get(FACTS)
      row=0 if row.nil?
      row if (0..2).include?(row)
    end

    def prepare_catalog!
      return false unless GameData::Move.exists?(:FLAMECHARGE) && (stock=GameData::Item.try_get(:TM43))
      if !GameData::Item.exists?(TM)
        GameData::Item.register(id:TM,real_name:"TM43 (Alola)",real_name_plural:"TMs43 (Alola)",
          pocket:stock.pocket,price:0,sell_price:0,field_use:3,consumable:false,show_quantity:false,
          move: :FLAMECHARGE,real_description:"Ensina Flame Charge. Máquina regional recebida de Colress.")
      end
      e=GameData::Item.get(TM)
      e.is_TM? && e.move==:FLAMECHARGE && GameData::Item.get(:TM43).equal?(stock)
    end

    def owns?(action)
      *args,sprite=ACTORS.fetch(action)
      e=X.actor(*args)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01LushCorridor.#{action}"],[]])
    end

    def crossing?(key)
      row=stage
      return false unless row && row>=1 && [6017,6014,6048].all? { |i| File.file?("Data/Map#{i}.rxdata") } &&
        !$PokemonGlobal.surfing
      *args,dest=PORTS.fetch(key)
      e=X.actor(*args)
      valid=e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01LushCorridor.#{key}?"],dest,[],[]])
      BlueAlolaV01LushPetals.reveal if valid && key==:into_jungle && defined?(BlueAlolaV01LushPetals)
      valid
    end
    def north_five?; crossing?(:north_five); end
    def into_eight?; crossing?(:into_eight); end
    def into_jungle?; crossing?(:into_jungle); end
    def out_jungle?; crossing?(:out_jungle); end

    def colress
      @outcome=:blocked
      row=stage
      return unless row && owns?(:colress)
      if row==0
        say("Colress: Estudo como o vínculo com um treinador ajuda um Pokémon a mostrar toda a sua força.")
        $PokemonGlobal.instance_variable_set(FACTS,1)
      end
      if stage==2
        say("Colress: Continue a fortalecer o vínculo com a sua equipe.")
        return @outcome=:already_given
      end
      return @outcome=:missing_catalog unless prepare_catalog!
      before=INV.inventory
      if before.fetch(TM,0)==0
        unless $bag.can_add?(TM,1) && $bag.add(TM,1)
          A.need(INV.inventory==before,"Colress bag changed despite a refused TM")
          say("Colress: Volte quando tiver espaço para a máquina da região.")
          return @outcome=:bag_full
        end
        A.need(INV.inventory==before.merge(TM=>1),"Colress gave something other than the regional TM")
      end
      $PokemonGlobal.instance_variable_set(FACTS,2)
      say("Colress: Tome o TM43 de Alola. Ele ensina Flame Charge.")
      @outcome=:given
    end

    def mallow
      @outcome=:blocked
      return unless stage && stage>=1 && owns?(:mallow)
      if defined?(BlueAlolaV01LushPetals) && BlueAlolaV01LushPetals.active?
        return @outcome=BlueAlolaV01LushPetals.mallow
      end
      if defined?(BlueAlolaV01LushForage)
        @outcome=BlueAlolaV01LushForage.meet_mallow
      else
        say("Mallow está organizando a prova da floresta.")
        @outcome=:awaiting_trial
      end
      return @outcome
    end
  end
end
