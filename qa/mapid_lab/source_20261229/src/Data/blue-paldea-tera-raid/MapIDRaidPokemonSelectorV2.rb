# Pre-raid Pokémon selection. Native read-only party/box cursor views;
# no organize/deposit/withdraw/item/mark/rename/release screens.
# Actual reference is returned only after validating its original location.
module MapIDRaidPokemonSelector
  def self.tr(pt,en)
    defined?(BlueLocale) && BlueLocale.enabled? ? pt : en
  end
  def self.eligible?(pokemon)
    pokemon.is_a?(Pokemon) && !pokemon.egg?
  end
  # Fainted Pokémon intentionally eligible: the raid combat clone heals
  # before battle. This function never heals the actual selected reference.
  def self.copy(value)
    Marshal.load(Marshal.dump(value))
  end
  def self.bind!(authorized:false)
    return false unless authorized.equal?(true) && defined?(PokemonParty_Scene) &&
      defined?(PokemonPartyScreen) && defined?(PokemonStorageScene) &&
      defined?(PokemonStorageScreen) && defined?(PokemonStorage)
    @ready=true
  end
  def self.ready?; @ready==true; end

  def self.party_record(index,expected=nil,player=$player)
    return nil unless player && index.is_a?(Integer) && index>=0 && index<player.party.length
    pokemon=player.party[index]
    return nil unless eligible?(pokemon) && (!expected || expected.equal?(pokemon))
    {pokemon:pokemon,origin: :party,party_index:index}.freeze
  end
  def self.box_record(box,slot,expected=nil,storage=$PokemonStorage)
    return nil unless storage && box.is_a?(Integer) && slot.is_a?(Integer) &&
      box>=0 && box<storage.maxBoxes && slot>=0 && slot<storage.maxPokemon(box)
    pokemon=storage[box,slot]
    return nil unless eligible?(pokemon) && (!expected || expected.equal?(pokemon))
    {pokemon:pokemon,origin: :box,box:box,slot:slot}.freeze
  end

  # Native PokemonBoxSprite#getBoxBitmap can normalize a legacy wallpaper
  # by writing to its box object's background. Native storage UI also writes
  # currentBox during navigation. This detached presentation adapter ensures
  # neither touches the original PC or its Pokémon. No mutation delegation.
  # Boxes are copied lazily only when navigated, not all loaded at once.
  class StorageView
    attr_reader :currentBox,:party
    def initialize(storage,party)
      @source=storage
      @count=storage.maxBoxes
      raise ArgumentError,"no native PC boxes" unless @count.is_a?(Integer) && @count>0
      @currentBox=(storage.currentBox.to_i).clamp(0,@count-1)
      @party=party.map{|p|MapIDRaidPokemonSelector.copy(p)}
      @boxes={}
      @refs={}
    end
    def maxBoxes; @count;end
    def currentBox=(i)
      raise ArgumentError,"invalid preview box" unless i.is_a?(Integer) && i.between?(0,@count-1)
      @currentBox=i
    end
    def box_copy(index)
      raise ArgumentError,"invalid preview box" unless index.is_a?(Integer) && index.between?(0,@count-1)
      return @boxes[index] if @boxes.key?(index)
      native=@source[index]
      @refs[index]=(0...@source.maxPokemon(index)).map{|slot|@source[index,slot]}
      @boxes[index]=MapIDRaidPokemonSelector.copy(native)
    end
    def [](box,slot=nil)
      source=box==-1 ? @party : box_copy(box)
      slot.nil? ? source : source[slot]
    end
    def maxPokemon(box)
      return Settings::MAX_PARTY_SIZE if box==-1
      return 0 unless box.is_a?(Integer) && box.between?(0,@count-1)
      box_copy(box).length
    end
    def original_reference(box,slot)
      box_copy(box)
      @refs[box][slot]
    end
    def isAvailableWallpaper?(index)
      # Native accessor may initialize the original unlocked wallpaper array.
      # Basic designs suffice for this read-only chooser. The engine can
      # normalize an unavailable legacy wallpaper only on the detached box.
      index.is_a?(Integer) && index>=0 && index<PokemonStorage::BASICWALLPAPERQTY
    end
  end

  def self.party_list_select
    owner=$player;refs=owner.party.dup
    available=refs.each_index.select{|i|eligible?(refs[i])}
    return nil if available.empty?
    labels=available.map do |i|
      p=refs[i]
      "#{i+1}. #{p.name}  Nv.#{p.level}"+(p.fainted? ? tr(" (desmaiado)"," (fainted)") : "")
    end+[tr("Voltar","Back")]
    n=BlueBattleLab.choose(tr("Escolha o Pokémon da equipe","Choose a party Pokémon"),labels,0)
    return nil unless n.is_a?(Integer) && n>=0 && n<available.length && owner.equal?($player)
    i=available[n]
    party_record(i,refs[i],owner)
  end
  def self.party_select
    player=$player
    refs=player.party.dup
    return nil unless refs.any?{|p|eligible?(p)}
    display=refs.map{|p|copy(p)}
    scene=PokemonParty_Scene.new
    screen=PokemonPartyScreen.new(scene,display)
    annotations=display.map{|p|eligible?(p) ? tr("Disponível","Available") : tr("Ovo","Egg")}
    started=false
    result=nil
    begin
      # Actual native party selection primitive, no contextual action menu,
      # switching mode or storage access. Display is detached from roster.
      scene.pbStartScene(display,tr("Selecione um Pokémon para a incursão.","Choose a Pokémon for the raid."),annotations,false,false)
      started=true
      loop do
        index=scene.pbChoosePokemon(false,-1,0)
        break if !index.is_a?(Integer) || index<0
        next if index>=refs.length
        result=party_record(index,refs[index],player)
        if result && player.equal?($player)
          break
        end
        result=nil
        screen.pbDisplay(tr("Ovos não participam de incursões.","Eggs cannot join raids."))
      end
    ensure
      scene.pbEndScene if started
      # Native start could raise after allocating its viewport; clean only
      # our presentation sprites, not any global game scene.
      if !started && scene.instance_variable_get(:@sprites).is_a?(Hash)
        pbDisposeSpriteHash(scene.instance_variable_get(:@sprites))
        v=scene.instance_variable_get(:@viewport)
        v.dispose if v && !v.disposed?
      end
    end
    result
  rescue StandardError,ScriptError=>e
    warn("TERA_RAID_NATIVE_PARTY_VIEW_UNAVAILABLE #{e.class}: #{e.message}")
    party_list_select
  end

  def self.boxes_available(storage)
    return [] unless storage
    (0...storage.maxBoxes).filter_map do |box|
      slots=(0...storage.maxPokemon(box)).select{|slot|eligible?(storage[box,slot])}
      [box,slots] unless slots.empty?
    end
  end
  def self.box_list_select(storage)
    # Safe fallback if a native UI mod does not support the read-only
    # adapter. Lists only actually occupied eligible native PC slots.
    loop do
      boxes=boxes_available(storage)
      return nil if boxes.empty?
      labels=boxes.map do |box,slots|
        native=storage[box]
        "#{native.name} (#{slots.size})"
      end+[tr("Voltar","Back")]
      b=BlueBattleLab.choose(tr("Caixas: escolha a caixa","Boxes: choose a box"),labels,0)
      return nil unless b.is_a?(Integer) && b>=0 && b<boxes.length
      box,slots=boxes[b]
      refs=slots.map{|slot|storage[box,slot]}
      labels=refs.each_with_index.map do |p,i|
        "#{slots[i]+1}. #{p.name}  Nv.#{p.level}"+(p.fainted? ? tr(" (desmaiado)"," (fainted)") : "")
      end+[tr("Voltar","Back")]
      i=BlueBattleLab.choose(tr("Escolha o Pokémon da caixa","Choose a boxed Pokémon"),labels,0)
      next unless i.is_a?(Integer) && i>=0 && i<refs.length
      result=box_record(box,slots[i],refs[i],storage)
      return result if result && storage.equal?($PokemonStorage)
      pbMessage(tr("A posição mudou. Selecione novamente.","The position changed. Choose again."))
    end
  end
  def self.box_select
    source=$PokemonStorage
    return nil unless source && !boxes_available(source).empty?
    view=StorageView.new(source,$player.party)
    scene=PokemonStorageScene.new
    screen=PokemonStorageScreen.new(scene,view)
    started=false
    failure=nil
    result=nil
    old_storage=$game_temp.in_storage
    begin
      $game_temp.in_storage=true
      # Native command 1 bounds the cursor to the box (no organize/mass
      # release quickswap). Use pbSelectBox directly; do NOT call
      # PokemonStorageScreen#pbChoosePokemon / #pbStartScreen (they expose
      # withdraw, mark, item, rename and other mutations).
      screen.heldpkmn=nil if screen.respond_to?(:heldpkmn=)
      scene.pbStartBox(screen,1)
      started=true
      scene.pbDisplay(tr("Escolha um Pokémon. Ele permanecerá nesta caixa.","Choose a Pokémon. It will stay in this box."))
      loop do
        selected=scene.pbSelectBox(view.party)
        break unless selected.is_a?(Array) && selected.length>=2
        box,slot=selected
        break if box==-3   # Native close button.
        if box==-2
          result=:party;break
        elsif box==-4
          scene.pbDisplay(tr("Use as setas ou L/R para mudar de caixa.","Use arrows or L/R to change boxes."))
          next
        end
        next unless box.is_a?(Integer) && slot.is_a?(Integer) &&
          box>=0 && box<view.maxBoxes && slot>=0 && slot<view.maxPokemon(box)
        original=view.original_reference(box,slot)
        next unless original
        result=box_record(box,slot,original,source)
        if result && source.equal?($PokemonStorage)
          break
        end
        result=nil
        scene.pbDisplay(tr("Ovos não participam de incursões.","Eggs cannot join raids."))
      end
    rescue StandardError,ScriptError=>e
      failure=e
      warn("TERA_RAID_NATIVE_BOX_VIEW_REFUSED #{e.class}: #{e.message}")
    ensure
      begin
        scene.pbCloseBox if started
      rescue StandardError,ScriptError=>close_error
        warn("TERA_RAID_BOX_VIEW_CLOSE #{close_error.class}: #{close_error.message}")
      ensure
        begin
          sprites=scene.instance_variable_get(:@sprites)
          if sprites.is_a?(Hash) && !sprites.empty?
            pbDisposeSpriteHash(sprites)
          end
          if !started
            marking=scene.instance_variable_get(:@markingbitmap)
            marking.dispose if marking
          end
          [:@viewport,:@bgviewport,:@boxviewport,:@boxsidesviewport,:@arrowviewport].each do |key|
            v=scene.instance_variable_get(key)
            v.dispose if v && !v.disposed?
          end
        ensure
          $game_temp.in_storage=old_storage
        end
      end
    end
    return box_list_select(source) if failure && source.equal?($PokemonStorage)
    result
  rescue StandardError,ScriptError=>error
    warn("TERA_RAID_NATIVE_BOX_VIEW_UNAVAILABLE #{error.class}: #{error.message}")
    source && source.equal?($PokemonStorage) ? box_list_select(source) : nil
  end
  def self.select
    return nil unless ready? && $player && $game_temp && !$game_temp.in_battle
    loop do
      party=$player.party.any?{|p|eligible?(p)}
      boxes=!boxes_available($PokemonStorage).empty?
      return nil unless party || boxes
      routes=[];labels=[]
      if party
        routes<<:party;labels<<tr("Equipe","Party")
      end
      if boxes
        routes<<:box;labels<<tr("Caixas do PC","PC Boxes")
      end
      labels<<tr("Cancelar","Cancel")
      n=BlueBattleLab.choose(tr("Pokémon para a Teraincursão","Pokémon for Tera Raid"),labels,0)
      return nil unless n.is_a?(Integer) && n>=0 && n<routes.length
      result=routes[n]==:party ? party_select : box_select
      result=party_select if result==:party
      return result if result.is_a?(Hash)
      # Back from either native view returns to the source choice; Cancel
      # exits cleanly. No move, heal, reward or save operation is performed.
    end
  end
end
