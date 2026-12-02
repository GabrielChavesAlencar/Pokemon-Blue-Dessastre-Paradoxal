# Native QA deposit only.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoCianwoodPharmacyCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  SOURCE="Data/blue-johto-lighthouse-jasmine-source.rb".freeze
  SCRIPT="JohtoCianwoodPharmacyCheck.native_pharmacy".freeze
  SPRITE="NPC_DPP_PokeMart_Man".freeze
  REQ="olivine_medicine_requested".freeze
  GOT="cianwood_medicine_received".freeze
  VISIT="cianwood_visited".freeze
  ID=:SECRETPOTION
  ITEM_NAME="Secret Potion".freeze
  ITEM_DISK="Data/items.dat".freeze
  READY="Data/blue-johto-medicine-ready.txt".freeze
  READY_WORD="BLUE_JOHTO_MEDICINE_V1_READY".freeze
  POCKET=8
  RESERVED="Farmaceutico: esta medicina foi reservada ao Ampharos do farol.".freeze
  GIVEN="Farmaceutico: entregue esta medicina a Jasmine em Olivine.".freeze
  REMIND="Farmaceutico: leve logo a medicina para Ampharos.".freeze
  MSG=[RESERVED,GIVEN,REMIND].freeze
  def self.need(ok,msg); O.require!(ok,"Medicina Cianwood QA: #{msg}"); end

  module Witness
    def pbMessage(message,*args)
      JohtoCianwoodPharmacyCheck.observe_message(message,args)
    end
    def pbReceiveItem(item,*params)
      JohtoCianwoodPharmacyCheck.observe_receive(item,params)
    end
  end

  def self.observe_message(message,args)
    need(@arming && args.empty?,"Mensagem sem ação física")
    if @receiving
      need(message==@receipt_text[@item_messages.size],"Recibo stock: #{message.inspect}")
      @item_messages<<message
    else
      need(message==MSG[@messages.size],"Fala original: #{message.inspect}")
      @messages<<message
    end
    nil
  end

  def self.observe_receive(item,params)
    need(@arming && !@receiving && item==ID && params.empty? && @received_calls==0 &&
         @flags[REQ]==true && !@flags.key?(GOT) && $bag.quantity(ID)==0 &&
         @decisions==[0,0],"Depósito fora de fase")
    @received_calls+=1
    @receiving=true
    answer=@native_receive.call(item,*params)
    need(answer==true && $bag.quantity(ID)==1 && @item_messages==@receipt_text,
         "Depósito stock inválido")
    answer
  ensure
    @receiving=false
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_CIANWOOD_MEDICINE_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.size==2 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora de QA")
    [ls[1],ids]
  end

  def self.map(id,indoor,factory)
    m=$game_map
    name=indoor ? "Cianwood Pharmacy Clean-Room QA" : "Cianwood Original Dock Regional QA"
    dim=indoor ? [11,11] : [42,66]
    need(m.map_id==id && m.name==name && [m.width,m.height]==dim &&
         m.events.keys.sort==(indoor ? [1,2] : [1]) && m.metadata.outdoor_map==!indoor &&
         (!indoor || m.tileset_id==26) && $map_factory.equal?(factory) &&
         factory.maps.compact.map(&:map_id)==[id] && !$game_temp.player_transferring &&
         !pbMapInterpreter.running?,"Mapa fora de QA")
    O.on_foot!
  end

  def self.native_pharmacy
    interp=pbMapInterpreter
    need(@arming && O.position==@stand && $game_player.direction==8 &&
         interp.running? && interp.instance_variable_get(:@event_id)==2,"Ação não nativa")
    idx=@decisions.size-1
    need((0..2).cover?(idx),"Interação inesperada")
    before=@flags.dup
    accepted=@original.call
    want=idx==1
    before[GOT]=true if want
    need(accepted==want && @flags==before && @messages==MSG.take(idx+1),
         "Estado/diálogo divergiu")
    @decisions<<(accepted ? 1 : 0)
    @counts<<$bag.quantity(ID)
  end

  def self.talk(ev)
    need(O.position==@stand && !ev.starting && !pbMapInterpreter.running?,"Interpretador ocupado")
    $game_player.turn_generic(8)
    need($map_factory.getFacingTile(8,$game_player)==[@stand[0],5,5] &&
         $game_player.check_event_trigger_there([0]) && ev.starting,"A não iniciou")
    interp=pbMapInterpreter; interp.setup_starting_event
    need(interp.running? && interp.instance_variable_get(:@event_id)==2,"A em outro evento")
    @arming=true
    limit=System.uptime+5
    while interp.running?
      interp.update
      need(System.uptime<limit && !$game_temp.player_transferring,"Ação não terminou")
      Graphics.update
    end
    need(O.position==@stand && !ev.starting,"Ação moveu jogador")
  ensure
    @arming=false
  end

  def self.register_runtime_item
    j=BlueJohtoOlivineCianwood
    table=GameData::Item::DATA
    native=GameData::Item.get(:DEVONSCOPE)
    need(j::MEDICINE_ITEM==ID && j::MEDICINE_READY==READY && j::MEDICINE_READY_VALUE==READY_WORD &&
         File.file?(READY) && !File.symlink?(READY) && File.binread(READY,64)==READY_WORD+LF &&
         j.marker?(READY,READY_WORD),"Marcador inválido")
    need(table.size==1179 && !GameData::Item.exists?(ID) &&
         [native.pocket,native.field_use,native.battle_use,native.price,native.sell_price,native.consumable]==
           [POCKET,0,0,0,0,false] && native.is_key_item?,"Bolso stock inválido")
    @disk=File.binread(ITEM_DISK,300_000)
    @stock=Marshal.dump(table)
    @initial_size=1179
    GameData::Item.register({id:ID,real_name:ITEM_NAME,real_name_plural:"Secret Potions",
      real_description:"Quest medicine from the Cianwood pharmacy.",pocket:POCKET,
      price:0,sell_price:0,bp_price:0,field_use:0,battle_use:0,flags:["KeyItem"],consumable:false,show_quantity:false})
    @own_item=GameData::Item.get(ID)
    @during_size=table.size
    need(@during_size==1180 && Marshal.dump(table.reject { |k,_| k==ID })==@stock &&
         [@own_item.id,@own_item.pocket,@own_item.field_use,@own_item.battle_use,@own_item.price,
          @own_item.sell_price,@own_item.consumable,@own_item.show_quantity,@own_item.move]==
         [ID,POCKET,0,0,0,0,false,false,nil] && @own_item.is_key_item?,
         "Registro KeyItem inválido")
    name=@own_item.portion_name
    @receipt_text=["\\me[Key item get]"+_INTL("You obtained a \\c[1]{1}\\c[0]!",name)+"\\wtnp[40]",
      _INTL("You put the {1} in\\nyour Bag's <icon=bagPocket{2}>\\c[1]{3}\\c[0] pocket.",
            name,POCKET,PokemonBag.pocket_names[POCKET-1])]
  end

  def self.run(cfg,out)
    token,(c,r)=decode(File.binread(cfg,221)); home=[c,38,37]
    Q.phase("CIANWOOD_MEDICINE_NATIVE_REGISTRATION")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Início fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load SOURCE
    j=BlueJohtoOlivineCianwood
    @original=j.method(:pharmacy)
    @native_receive=j.method(:pbReceiveItem)
    anchor=Object.instance_method(:pbBuyPrize)
    rx,rxln=@native_receive.source_location
    ax,axln=anchor.source_location
    need(@original.owner==j.singleton_class && @original.receiver.equal?(j) &&
         @original.parameters.empty? && File.realpath(@original.source_location.first)==File.realpath(SOURCE) &&
         @native_receive.owner==Object && @native_receive.receiver.equal?(j) &&
         @native_receive.parameters==[[:req,:item],[:opt,:quantity]] && anchor.owner==Object &&
         rx && rx==ax && rxln==706 && axln-rxln==35,"Fonte original inválida")
    @messages=[]; @item_messages=[]; @decisions=[]; @counts=[]; @received_calls=0
    j.singleton_class.prepend(Witness)
    O.start_new
    factory=$map_factory; map(c,false,factory)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
         ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
         !$game_switches[96] && !$game_switches[97],"Partida não isolada")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    @flags=j.progress
    need(@flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Estado frio inválido")
    register_runtime_item
    cold=Marshal.dump(state)
    need(@original.call==false && @messages.empty? && Marshal.dump(state)==cold && $bag.quantity(ID)==0,
         "Progrediu antes da chegada")
    @decisions<<0; @counts<<0
    @flags[VISIT]=true
    expected=Marshal.load(Marshal.dump(state))
    bag=Marshal.dump($bag); pockets=Marshal.load(Marshal.dump($bag.pockets))
    switches=Marshal.dump($game_switches); badges=$player.badges.dup
    d=$stats.distance_walked; b=$stats.bump_count; surf=$stats.surf_count; wet=$stats.distance_surfed
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    enter=Q.cross(scene,c,1,[22,50],r,[5,8],8)
    map(r,true,factory)
    ev=$game_map.events.fetch(2)
    need([ev.x,ev.y]==[5,5] && ev.trigger==0 && !ev.through && ev.character_name==SPRITE &&
         ev.list.map(&:code)==[355,0] && ev.list.first.parameters==[SCRIPT],"Atendente inválido")
    @stand=[r,5,6]; legs=[enter["steps"],O.dry_walk(@stand)]
    Q.phase("CIANWOOD_MEDICINE_READY_NO_REQUEST_REFUSED")
    need(!@flags.key?(REQ) && !@flags.key?(GOT),"Pedido antecipado")
    talk(ev)
    need(@messages==[RESERVED] && state==expected && $bag.quantity(ID)==0 && Marshal.dump($bag)==bag &&
         @received_calls==0,"Item vazou")

    Q.phase("CIANWOOD_MEDICINE_AUTHORED_NATIVE_DEPOSIT")
    @flags[REQ]=true
    expected["johto_pilot"].merge!({REQ=>true,GOT=>true})
    talk(ev)
    pockets[POCKET]<<[ID,1]
    need(state==expected && $bag.quantity(ID)==1 && $bag.pockets==pockets && @received_calls==1,
         "Bolsa/quantidade divergente")
    after=Marshal.dump($bag)

    Q.phase("CIANWOOD_MEDICINE_NO_DUPLICATE_AND_RETURN")
    talk(ev)
    need(state==expected && Marshal.dump($bag)==after && @messages==MSG && @received_calls==1 &&
         @decisions==[0,0,1,0] && @counts==[0,0,1,1],"Retorno duplicou")
    leave=Q.cross(scene,r,1,[5,9],c,[22,51],2); map(c,false,factory)
    legs<<leave["steps"]<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[31,2,3,30] && stats==[66,66,0,0,0] && O.position==home &&
         $player.autosave_steps==66 && $stats.distance_walked-d==66 && $stats.bump_count==b &&
         $stats.surf_count==surf && $stats.distance_surfed==wet && audit[:landings].empty? &&
         $game_system.save_count==audit[:save_count] && $player.badges==badges && $player.party.empty? &&
         Marshal.dump($bag)==after && Marshal.dump($game_switches)==switches &&
         $PokemonGlobal.blue_regions.equal?(state) && state==expected &&
         BlueRegions.local_achievements(state,"JOHTO").empty? && !defined?(BlueJohtoJasmine),
         "Retorno/estado divergente")
    witnessed=[@received_calls,$bag.quantity(ID),1,POCKET,@own_item.field_use,@own_item.battle_use]
    table=GameData::Item::DATA
    need($bag.remove(ID,1)==true && Marshal.dump($bag)==bag && table.delete(ID).equal?(@own_item) &&
         Marshal.dump(table)==@stock && File.binread(ITEM_DISK,300_000)==@disk &&
         File.binread(READY,64)==READY_WORD+LF,"Limpeza alterou estado")
    catalog=[@initial_size,@during_size,table.size,GameData::Item.exists?(ID) ? 1 : 0]
    data=[home,legs,enter["touched"]+enter["arrived"],[*@stand,8,5,5],@decisions,@counts,witnessed,catalog,
          leave["touched"]+leave["arrived"],O.position,stats]
    File.binwrite(out,(["JOHTO_CIANWOOD_MEDICINE_RESULT_V1",token]+data.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    @arming=@receiving=false
    if @own_item && GameData::Item::DATA[ID].equal?(@own_item)
      GameData::Item::DATA.delete(ID)
    end
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
