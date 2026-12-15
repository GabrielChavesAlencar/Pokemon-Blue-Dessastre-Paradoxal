# Paldea-only QA rewards; no registration or writes merely by loading this file.
module PaldeaOpeningFarewell
  A=PaldeaOpeningStarter
  ITEM=:PALDEA_MOM_SANDWICH
  POTION=:POTION
  CASH=10_000
  SCENE="Paldea: Mom's farewell [QA]".freeze
  GATES={8000=>"Paldea: gate to Poco Path [QA]",8028=>"Paldea: return to Cabo Poco [QA]"}.freeze

  def self.register_lunch
    keys=GameData::Item.get(:BICYCLE)
    raise "No native key-item pocket" unless keys.is_key_item?
    if GameData::Item.exists?(ITEM)
      thing=GameData::Item.get(ITEM)
      raise "Paldea item registration collision" unless thing.has_flag?("PaldeaOpeningLunch") &&
                                                       thing.is_key_item? && thing.pocket==keys.pocket
      return ITEM
    end
    GameData::Item.register({
      id:ITEM,real_name:"Sanduíche da Mãe",real_name_plural:"Sanduíches da Mãe",
      real_description:"Um lanche preparado para seu primeiro dia na Academia.",
      pocket:keys.pocket,price:0,sell_price:0,consumable:false,flags:["KeyItem","PaldeaOpeningLunch"]
    })
    ITEM
  end

  def self.owner?(map,event,id,expected)
    !!expected && map && event && id.is_a?(Integer) && id>0 && map.events[id].equal?(event) &&
      event.respond_to?(:name) && event.name==expected
  end

  def self.finished?(global)
    rows=A.current_state(global)
    !!(A::Fact.fact_species(rows) && %w[win loss].include?(rows["nemona_beach_result"]) &&
      rows["nemona_beach_dex"]==true && rows["mom_farewell"]==true)
  end

  def self.claim(global:,player:,bag:,map:,event:,id:,registration:)
    return :wrong_owner unless map && map.map_id==8000 && owner?(map,event,id,SCENE)
    rows=A.current_state(global)
    return :beach_required unless A::Fact.fact_species(rows) && %w[win loss].include?(rows["nemona_beach_result"]) &&
                                  rows["nemona_beach_dex"]==true
    return :already_delivered if rows["mom_farewell"]==true
    return :item_unavailable unless registration.call==ITEM
    return :unexpected_lunch unless bag.quantity(ITEM)==0
    return :bag_full unless bag.can_add?(POTION,5) && bag.can_add?(ITEM,1)
    pockets=bag.pockets
    previous=Marshal.load(Marshal.dump(pockets))
    money=player.money
    potions=bag.quantity(POTION)
    begin
      unless bag.add_all(POTION,5) && bag.add_all(ITEM,1) && bag.quantity(ITEM)==1 &&
             bag.quantity(POTION)==potions+5
        pockets.replace(previous)
        return :bag_full
      end
      player.money=money+CASH
      if player.money!=money+CASH
        pockets.replace(previous)
        player.money=money
        return :cash_capacity
      end
      global.instance_variable_set(A::STORE,rows.merge("mom_farewell"=>true).freeze)
    rescue StandardError
      pockets.replace(previous)
      player.money=money
      return :delivery_failed
    end
    :delivered
  end

  def self.on_farewell(id,event)
    result=claim(global:$PokemonGlobal,player:$player,bag:$bag,map:$game_map,event:event,id:id,
                 registration: method(:register_lunch))
    case result
    when :delivered
      pbMessage("Mãe: Leve um sanduíche, cinco Poções e dinheiro para o primeiro dia. Cuide bem do seu parceiro!")
    when :bag_full
      pbMessage("Mãe: Abra espaço na bolsa e fale comigo de novo. Guardei seus presentes.")
    end
    result
  end

  def self.gate_ready?(id,event)
    owner?($game_map,event,id,GATES[$game_map.map_id]) && finished?($PokemonGlobal)
  end
end
