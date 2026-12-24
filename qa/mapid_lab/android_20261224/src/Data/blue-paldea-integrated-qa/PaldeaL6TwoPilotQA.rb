# frozen_string_literal: true
# QA: loading this file alone adds no hooks. The sealed boot owns the bind.
# V14 adds file-pinned rows on the permanent QA base, with the V12 event contract stable.
module PaldeaL6TwoPilot
  BOOT_PREIMAGE='e9ead9bf3f6baca65f9c93b76f860d7e026b6d859ae672a0eeaa94eda3f4bffa'
  ROOT='/storage/emulated/0/Download/BlueMapID-Paldea-OFFLINE-QA-westroad00a1'
  PREFIX='Paldea02-20261219-8f61-'
  NATURAL_WIDE_PATH="Data/blue-paldea-integrated-qa/PaldeaWildNaturalWideQA.rb"
  SHAPE_PATH="Data/blue-paldea-integrated-qa/PaldeaWildSul3CompositeShapeQA.rb"
  SURF_PATH="Data/blue-paldea-integrated-qa/PaldeaLeste2CanalSurfQA.rb"
  MINE_WIDE_PATH="Data/blue-paldea-integrated-qa/PaldeaWildEastThreeMineQA.rb"
  AUDIO_WIDE_PATH="Data/blue-paldea-integrated-qa/PaldeaQAWildProvinceAudio.rb"
  LEGACY_WIDE_PATH="Data/blue-paldea-integrated-qa/PaldeaWildLegacyWestWideQA.rb"
  ANNEX_WIDE_PATH="Data/blue-paldea-integrated-qa/PaldeaWildAnnexWideQA.rb"
  URBAN_WIDE_PATH="Data/blue-paldea-integrated-qa/PaldeaWildUrbanWideQA.rb"
  URBAN_PATH="Data/blue-paldea-integrated-qa/PaldeaWildUrbanOutskirtsQA.rb"
  GUARD_PATH="Data/blue-paldea-integrated-qa/PaldeaStarGuardNativeBalanceQA.rb"
  BALANCE_PATH="Data/blue-paldea-integrated-qa/PaldeaL5NativeTrainerBalanceQA.rb"
  MODULE_PATH="Data/blue-paldea-integrated-qa/PaldeaL6TwoPilotQA.rb"
  BOOT_PATH="Data/kalos-android-boot.rb"
  ANCHOR="ensure\n  paldea_fastboot_fallback ="
  REQUIRED={
    'Data/blue-paldea-opening/Pins.txt'=>'9cd8f74fcf399b0e60d117ab740cf7df9ad980a38f67f4073573c18a2f415520',
    'Data/blue-paldea-opening/NativePort.rb'=>'c17b69ace870e1bc9d3179b5d7d4298750648588c103009db16d31878cdc2fdc',
    'Data/blue-paldea-opening/Map8034.rxdata'=>'7dc79540c550c035a21ad8c9705d4310d848f4083fc942a404a6d7d413e151c6',
    'Data/blue-paldea-opening/DonorTilesets.rxdata'=>'1f0bc9ba60c716ebcfe183f43a86b3bc2ac6d8c4aad25046ac5a2265f650fdc5',
    'Data/blue-paldea-l5-expansion-qa/Map8092.rxdata'=>'7a6fcb89d75f8511ba8dcf1d555e99e52da4b17b6c75f481658c6b686d7c58d7',
    'Data/blue-paldea-l5-expansion-qa/Role8092.rxdata'=>'22c8f2233ffbae4eb190ab3d4c2fb1cf47808ce4d0661fb86a337ebfae93db54',
    'Data/blue-paldea-l5-expansion-qa/Info8092.rxdata'=>'216b88a8430d5b357e666537200ab43be7af7b85a80ade24aacb66568ea3ab82',
    'Data/blue-paldea-l5-expansion-qa/Map8093.rxdata'=>'06a74ce668d64139686689996fb53b934a511265eeb4b7bf24eb2bb4b09694cd',
    'Data/blue-paldea-l5-expansion-qa/Role8093.rxdata'=>'b76d177bbbe646a0a9343ad0601f2dabfdca4f8ee23054310212b06a02a7949d',
    'Data/blue-paldea-l5-expansion-qa/Info8093.rxdata'=>'f197cd8e4bb52d374cf1ec1e539ecaba1890fa34e4d8fc5431461f1d992bb0bd',
    'Data/blue-paldea-l5-expansion-qa/PaldeaL5ExpansionQA.rb'=>'11374cec852f2c3ee7f1877f7595fd9163ae86802c8203829838d5c363b872cd',
    'Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR110LoteAtestadoQA.rb'=>'fb1a99778072e4b638d4abb6b907126449f430babb6fcad5ec285311e464df30',
    'Data/blue-paldea-integrated-qa/PaldeaGroundItemsR67ExtQA.rb'=>'b7aefbf1f8fcf9de85ed6db73ca149c5518a38ab44a1810709351f49a0252864',
    'Data/QA02Scripts.rxdata'=>'5fa62c6b33719c949201483dfda3ca7f55baa34cd6866213f2466b4d518bfb80',
    'Data/PluginScripts.rxdata'=>'f26052741aae78f33ad953350d644d606f1093fdc77417c0899d84a694ec901d',
    'Game.ini'=>'65b3ee32b3810d0c1138ffa3638b4d0cd0926947b9162bfabd913807f56cfa95',
    'Data/blue-paldea-integrated-qa/PaldeaGlaseadoCenterQAV4.rb'=>'c42ed1f0c37a54e9c0149dea6d77e307e4b9a1cdf0fd7efd432cc9f8eb6be9bb',
    'Data/blue-paldea-integrated-qa/PaldeaThreeCentersQA.rb'=>'38bb3dd4d53fd8f7e2f068fcb8b444c183e91773045bc96ec4ba67ce27eecb6c',
    'Data/blue-paldea-integrated-qa/PaldeaFiveTownCentersQA.rb'=>'1391b7f6de09f57f376a2d5b60580c539c0eafe43500183dfb0f7bf4f510c8f6',
    'Data/blue-paldea-integrated-qa/PaldeaRemainingHubsCentersQA.rb'=>'b1bbe2e1a8aa40f0d4bba772f7529a7408d007bb8044f7edf55e21ffa8c8ecc9',
    'Data/blue-paldea-integrated-qa/PaldeaNorte3Bridge15QA.rb'=>'4eed3cb9b745603d9acd4d2fac2f0ed00e0acd121e0ce952c2d3ea1699b0a307',
    'Data/blue-paldea-integrated-qa/PaldeaUrbanNaturalGroundAtlasQARev1.rb'=>'4532e54edfa902ffefb18f97f9392d92cac6375d1c701fe57da54130720b7b29',
    'Data/blue-paldea-l5-expansion-qa/PaldeaL5StoryAccessQA.rb'=>'633684d7671bc262c7a7d6c9cccc311702c2b91710c7565d75683167c5140376',
    'Data/blue-paldea-l5-expansion-qa/PaldeaL5SeaBoardingQA.rb'=>'a473342ced5ecdd550ad5628e44c61808c68ffe6c2cec236a7bf75763eea4bcf',
    'Data/blue-paldea-integrated-qa/PaldeaWildNaturalRoutesPilotQA.rb'=>'ff9b03b6ffaff889c4731d12c9fb8bec4eec1ec0c861ccec17af16ab1494e05a',
    'Data/blue-paldea-integrated-qa/PaldeaWildNaturalRoutesExtensionQA.rb'=>'6ebc4eecf067f2811fd0e4f2863531fe3ce097f1ecc8bfdc06699290ab896a4d',
    BALANCE_PATH=>'6e4544c69868b29e55e219809ddb704d6e12093e7038f4ac466c5a88185115e2',
    'Data/blue-paldea-integrated-qa/Gym.rb'=>'fd0749908a96b15a8f5d855e04133c51d19f24c67f5a9a01acc4a9014ef797f2',
    'Data/blue-paldea-integrated-qa/Campaign.rb'=>'707d5f0e4e7793e987e757fa26764e0534e8c144f54c4c7c9c0122786a5c09cb',
    GUARD_PATH=>'294fa19eb0d2f69a03b10bd126a329837913a8d0f0a849563aa73bc2c5c3f8e5',
    'Data/blue-paldea-integrated-qa/PaldeaGymAssistantNativeBalanceQA.rb'=>'faf8a872b6910eb365cefbb924ad05017e12fed3081e1584382ba9ea0fcd86bb',
    'Data/blue-paldea-integrated-qa/MapIDStarSegin.rb'=>'08720bd113847be0b4cd421fcb52dda20ecd5334fe5f1dfc011675195f621522',
    'Data/blue-paldea-integrated-qa/KofuExactDuel.rb'=>'e20b7632842a63855a7dc41189bc1ecfd99dc16fabb2eff3022ebb82f0f29fd0',
    'Data/items.dat'=>'abfc97dafad3dce891dfaffebc4b0304700b58b10dfde688b15174af4357daf7',
    'Graphics/Characters/Object ball.png'=>'749ce201df023237c76a5a1621ff21aa474ae04f6f6cb50aa051e43afe10fc7d'
  }.freeze
  # [pin,mid,eid,item,qty,x,y,ax,ay,role,w,h,role_name,tile]
  ROWS={
    8034=>[220981,8034,12847,:DIREHIT,1,48,33,49,33,305,116,50,'PaldeaApprovedGeometry8034',385].freeze,
    8092=>[219226,8092,11817,:FRESHWATER,3,41,14,40,14,610,64,43,'PaldeaL5Sul45Atlas',386].freeze
  }.freeze
  # Existing pilot rows remain byte-identical; six new rows only. Four withheld
  # rows would exclude nominal wild cells, so are deliberately omitted.
  EXTRA_ROWS=[
    [219236,8092,11825,:SODAPOP,2,14,29,14,30,610,64,43,'PaldeaL5Sul45Atlas',392,389].freeze,
    [219241,8093,11829,:ENERGYPOWDER,1,9,32,9,31,611,67,41,'PaldeaL5Sul45Atlas',390,390].freeze,
    [218533,8093,11389,:FRESHWATER,2,18,14,19,14,611,67,41,'PaldeaL5Sul45Atlas',389,392].freeze,
    [218556,8093,11410,:ENERGYROOT,1,13,14,13,13,611,67,41,'PaldeaL5Sul45Atlas',390,390].freeze,
    [218526,8093,11382,:REVIVE,1,23,8,24,8,611,67,41,'PaldeaL5Sul45Atlas',385,384].freeze,
    [218535,8093,11390,:POTION,1,19,10,20,10,611,67,41,'PaldeaL5Sul45Atlas',392,391].freeze
  ].freeze
  ALL_ROWS=(ROWS.values+EXTRA_ROWS).freeze
  V14_ROWS_PATH="Data/blue-paldea-integrated-qa/PaldeaL6RowsV15.rb".freeze
  V14_ROWS_SHA='18b730ceea08b6248c85230357c8fd279cbcc6599926f022cedd6adce928debf'
  V14_ALIASES_PATH="Data/blue-paldea-integrated-qa/PaldeaL6ConsumableAliasesV14.rb".freeze
  V14_ALIASES_SHA='6e629c43bee7d2905fb1067e7e648d4c37e3a4ad46a009cfff9a4c55ea85685a'
  def self.rows_for(mid)
    ALL_ROWS.select{|r|r[1]==mid} + EXTENSION_BY_MAP.fetch(mid,[])
  end
  def self.row_for(mid,eid)
    ALL_ROWS.find{|r|r[1]==mid && r[2]==eid} || EXTENSION_BY_EVENT[[mid,eid]]
  end
  def self.row_key(r);[r[1],r[2]];end
  def self.rows_valid?
    return false unless ALL_ROWS.map{|r|r[0]}.uniq.size==ALL_ROWS.size &&
      ALL_ROWS.map{|r|r[2]}.uniq.size==ALL_ROWS.size &&
      ALL_ROWS.map{|r|row_key(r)}.uniq.size==ALL_ROWS.size
    ALL_ROWS.all? do |r|
      r[4].is_a?(Integer) && r[4]>0 &&
      (r[5]-r[7]).abs+(r[6]-r[8]).abs==1 &&
      ALL_ROWS.none?{|other|!other.equal?(r) && other[1]==r[1] &&
        ([[other[5],other[6]],[other[7],other[8]]]&[[r[5],r[6]],[r[7],r[8]]]).any?}
    end
  end
  COMMAND='PaldeaL6TwoPilot.pickup(@event_id,get_character(0))'
  CACHE_CONTRACT='Paldea-L6-two-pilot-cache-v2'
  LOAD_SCOPE=:paldea_l6_two_cache_load_scope
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  # The existing eight rows keep their original event payload and dispatcher.
  # This guard applies only to new fixed items in the reviewed V13 rows.
  def self.extension_row?(r)
    EXTENSION_BY_EVENT[[r[1],r[2]]].equal?(r)
  end

  def self.extension_pins(verify)
    EXTENSION_MAPS.each_with_object({}) do |(mid,entry),passed|
      kind, files = entry
      verified = files.all? do |path, sha|
        begin
          verify.call(path,sha)==true
        rescue StandardError,ScriptError
          false
        end
      end
      passed[mid] = kind if verified
    end.freeze
  end

  def self.extension_access?(mid)
    case @extension_pins && @extension_pins[mid]
    when :native
      sample = EXTENSION_BY_MAP.fetch(mid).first
      BluePocoPaldeaNative.active?(mid) && BluePocoPaldeaNative::SLOT[mid]==sample[9] &&
        (mid==8014 || BluePocoPaldeaNative.dimensions(mid)==sample[10,2])
    when :integrated
      PaldeaIntegrated.approved?(mid)
    when :expansion
      PaldeaL5ExpansionQA.owned_clone? && PaldeaL5ExpansionQA.active?(mid) &&
        PaldeaL5ExpansionQA.locally_ready?(mid) &&
        EXTENSION_GATES.fetch(mid).all?{|gate|PaldeaL5ExpansionQA::GATES.include?(gate)}
    else
      false
    end
  end

  def self.zero_wild_delta?(zones, row)
    return false unless zones.is_a?(Hash) && zones.frozen? && zones.keys.sort==FINAL_ZONE_MAPS
    return true unless zones.key?(row[1])
    entry = zones[row[1]]
    return false unless entry.is_a?(Array)
    shape, cells = entry
    return false unless shape==row[10,2] && cells.is_a?(Hash) && cells.frozen?
    x, y = row[5,2]
    (-2..2).none? do |dx|
      reach = 2-dx.abs
      (-reach..reach).any?{|dy|cells.key?([x+dx,y+dy])}
    end
  end

  def self.extension_clear?(live, row)
    return true unless extension_row?(row)
    return false unless extension_access?(row[1])
    zones = PaldeaWildNaturalRoutesPilotQA.instance_variable_get(:@zones)
    return false unless zero_wild_delta?(zones,row)
    raw = live.instance_variable_get(:@map)
    cache_neighbors_clear?(raw,live,row,PaldeaGroundItemsR16QA)
  rescue StandardError,ScriptError
    false
  end

  def self.machine_item?(data,row)
    move = row[15]
    move && data && data.id==row[3] && data.move==move && row[4]==1 &&
      data.is_machine? && data.is_TR? && data.field_use==5 && data.consumed_after_use? &&
      !data.is_key_item? &&
      data.flags.is_a?(Array) && data.flags.none?{|flag|flag.to_s.casecmp?('KeyItem')}
  rescue StandardError,ScriptError
    false
  end

  def self.setup_v14_aliases(crypto)
    PaldeaAndroidDisposableProfile.verify!(V14_ALIASES_PATH,V14_ALIASES_SHA,crypto,64_000)
    load V14_ALIASES_PATH
    PaldeaL6ConsumableAliasesV14.bind!
  rescue StandardError,ScriptError => error
    Paldea02.fail_at("PALDEA_L6_V14_ALIASES_SKIPPED",error)
    false
  end

  def self.alias_ready?(item)
    defined?(PaldeaL6ConsumableAliasesV14) && PaldeaL6ConsumableAliasesV14.ready?(item)
  rescue StandardError,ScriptError
    false
  end

  def self.row_item?(data,row)
    return false if row[3].to_s.start_with?("PALDEA_L6_") && !alias_ready?(row[3])
    row[15] ? machine_item?(data,row) : valid_item?(data,row)
  end

  # The field event only awards the exact canonical item. Teaching and
  # consumption remain with the native machine handler.
  def self.stage_machine(live,row,base,flag,registered,data)
    raw = live.instance_variable_get(:@map)
    return nil unless machine_item?(data,row) && owner?(live) && access?(row[1]) &&
      floor?(live,raw,row) && extension_clear?(live,row) && clean?(raw,live,row,base,flag,registered)
    build_candidate(row,base)
  rescue StandardError,ScriptError
    nil
  end

  def self.collect_machine!(bag,switches,row,data,still_current)
    return false unless machine_item?(data,row)
    commit_pickup!(bag,switches,row,data,still_current)
  end

  def self.extension_rows_valid?
    all = ALL_ROWS + EXTENSION_ROWS
    return false unless all.map{|row|row[0]}.uniq.size==all.size &&
      all.map{|row|row[2]}.uniq.size==all.size
    occupied = {}
    all.all? do |row|
      x,y,ax,ay = row[5,4]
      w,h = row[10,2]
      seats = [[row[1],x,y],[row[1],ax,ay]]
      next false unless row[4].is_a?(Integer) && row[4]>0 &&
        (x-ax).abs+(y-ay).abs==1 && seats.none?{|seat|occupied.key?(seat)} &&
        [x,ax].all?{|v|v.between?(1,w-2)} && [y,ay].all?{|v|v.between?(1,h-2)}
      seats.each{|seat|occupied[seat]=true}
      true
    end
  end

  def self.pinned?(verify)
    REQUIRED.all?{|path,sha|verify.call(path,sha)==true}
  rescue StandardError,ScriptError
    false
  end

  def self.factory_owns?(factory,live)
    factory && factory.respond_to?(:maps) && factory.maps.is_a?(Array) &&
      factory.maps.count{|m|m && m.map_id==live.map_id}==1 &&
      factory.maps.any?{|m|m.equal?(live)}
  rescue StandardError,ScriptError
    false
  end

  def self.floor?(live,raw,r)
    return false unless raw && live.instance_variable_get(:@map).equal?(raw) &&
      live.map_id==r[1] && raw.tileset_id==r[9] && live.tileset_id==r[9] &&
      [raw.width,raw.height]==r[10,2] && live.tileset_name==r[12]
    [r[5,2],r[7,2]].zip([r[13],r[14]||r[13]]).all? do |(x,y),tile|
      (live.passages[tile]&15)==0 && live.priorities[tile]==0 && live.terrain_tags[tile]==0 &&
        [raw.data[x,y,0],raw.data[x,y,1],raw.data[x,y,2]]==[tile,0,0]
    end
  rescue StandardError,ScriptError
    false
  end

  def self.valid_item?(data,r)
    data && data.id==r[3] && !data.is_key_item? && !data.is_machine? &&
      data.flags.is_a?(Array) && data.flags.none?{|f|f.to_s.casecmp?('KeyItem')}
  rescue StandardError,ScriptError
    false
  end

  # No re-registration or replacement of existing R6/R67. Unattested flag
  # suppresses new spawn permanently; never resets self-switch A.
  def self.clean?(raw,live,r,base,flag,native_registered)
    return false if flag || native_registered || base.current_row(r[1],r[2])
    return false unless raw.events.is_a?(Hash) && live.events.is_a?(Hash)
    return false if raw.events.key?(r[2]) || live.events.key?(r[2])
    return false if base.protected?(raw,r[0],r[2],r[5],r[6])
    return false if raw.events.values.any?{|e|[e.x,e.y]==r[7,2]}
    live.events.values.none?{|e|[r[5,2],r[7,2]].include?([e.x,e.y])}
  rescue StandardError,ScriptError
    false
  end

  def self.stage(live,r,base,flag,native_registered,owner,access,item_data)
    raw=live.instance_variable_get(:@map)
    return nil unless owner.call(live) && access.call(r[1]) && floor?(live,raw,r) &&
      valid_item?(item_data,r) && clean?(raw,live,r,base,flag,native_registered)
    build_candidate(r,base)
  rescue StandardError,ScriptError
    nil
  end

  def self.build_candidate(r,base)
    candidate=base.build(r[2],[r[0],r[3],r[4],r[5],r[6],'Scarlet'])
    return nil unless candidate && candidate.pages.size==2 &&
      candidate.pages.all?{|page|page.trigger==0 && page.through==true} &&
      candidate.pages[1].condition.self_switch_valid && candidate.pages[1].condition.self_switch_ch=='A'
    cmd=candidate.pages[0].list[0]
    return nil unless cmd.code==355 && cmd.parameters==['PaldeaGroundItemsR16QA.pickup(@event_id,get_character(0))']
    # Only the detached new object's dispatcher is changed; native registry and
    # original event build/handlers remain byte-identical.
    cmd.parameters=[COMMAND]
    # Stable revision marker is part of the event object serialized by the
    # native map factory. Never read or write a save directly.
    candidate.instance_variable_set(:@paldea_l6_cache_contract,CACHE_CONTRACT)
    candidate
  rescue StandardError,ScriptError
    nil
  end



  # Canonical payload, aliased raw/live references, map identity and exact
  # position are required. A label or marker alone is insufficient.
  # A JoiPlay cold reload preserves ASCII bytes but may encode the default
  # self-switch string differently. Accept only this representation equivalence.
  CACHE_ASCII_ENCODINGS=[Encoding::UTF_8,Encoding::US_ASCII,Encoding::ASCII_8BIT].freeze
  def self.same_native_ascii_encoding?(left,right)
    left.is_a?(String) && right.is_a?(String) &&
      CACHE_ASCII_ENCODINGS.include?(left.encoding) && CACHE_ASCII_ENCODINGS.include?(right.encoding) &&
      left.ascii_only? && right.ascii_only? && left.b==right.b
  end

  # Validate exact graph topology, classes, ivars, values and ordering before
  # cloning. The mutation flag is used ONLY on a detached Marshal copy.
  def self.match_cache_graph?(left,right,normalize,forward={},reverse={},depth=0)
    return false if depth>24 || forward.size>2048 || left.class!=right.class
    case left
    when Integer,Float,Symbol,NilClass,TrueClass,FalseClass
      return Marshal.dump(left)==Marshal.dump(right)
    end
    lid=left.object_id;rid=right.object_id
    return forward[lid]==rid && reverse[rid]==lid if forward.key?(lid) || reverse.key?(rid)
    forward[lid]=rid;reverse[rid]=lid
    if left.is_a?(String)
      return false unless left.b==right.b
      if left.encoding!=right.encoding
        return false unless same_native_ascii_encoding?(left,right)
        left.force_encoding(right.encoding) if normalize
      end
    elsif left.is_a?(Array)
      return false unless left.size==right.size
      return false unless left.zip(right).all?{|x,y|match_cache_graph?(x,y,normalize,forward,reverse,depth+1)}
    elsif left.is_a?(Hash)
      return false unless left.size==right.size
      return false unless left.to_a.zip(right.to_a).all? do |(k,v),(rk,rv)|
        match_cache_graph?(k,rk,normalize,forward,reverse,depth+1) &&
          match_cache_graph?(v,rv,normalize,forward,reverse,depth+1)
      end
    elsif left.instance_variables.empty?
      return false unless Marshal.dump(left)==Marshal.dump(right)
    end
    ivars=left.instance_variables
    return false unless ivars==right.instance_variables
    ivars.all?{|k|match_cache_graph?(left.instance_variable_get(k),right.instance_variable_get(k),normalize,forward,reverse,depth+1)}
  rescue StandardError,ScriptError
    false
  end

  def self.canonical_cache_event?(actual,expected)
    live_bytes=Marshal.dump(actual)
    expected_bytes=Marshal.dump(expected)
    return true if live_bytes==expected_bytes
    return false unless match_cache_graph?(actual,expected,false)
    detached=Marshal.load(live_bytes)
    return false unless !detached.equal?(actual) && match_cache_graph?(detached,expected,true)
    # The actual cached event is never mutated. Full canonical byte comparison
    # still rejects any unmodeled discrepancy after ASCII encoding normalization.
    Marshal.dump(detached)==expected_bytes
  rescue StandardError,ScriptError
    false
  end

  def self.cache_payload?(raw_ev,live_ev,live,r,base)
    return false unless raw_ev.is_a?(RPG::Event) && live_ev.is_a?(Game_Event)
    expected=build_candidate(r,base)
    expected && raw_ev.instance_variable_get(:@paldea_l6_cache_contract)==CACHE_CONTRACT &&
      canonical_cache_event?(raw_ev,expected) &&
      live_ev.instance_variable_get(:@event).equal?(raw_ev) &&
      live_ev.instance_variable_get(:@map).equal?(live) &&
      live_ev.id==r[2] && live_ev.map_id==r[1] && live_ev.name==raw_ev.name &&
      [live_ev.x,live_ev.y]==r[5,2] &&
      [live_ev.instance_variable_get(:@original_x),live_ev.instance_variable_get(:@original_y)]==r[5,2] &&
      ![:@erased,:@route_erased,:@starting,:@move_route_forcing].any?{|k|live_ev.instance_variable_get(k)} &&
      live_ev.instance_variable_get(:@interpreter).nil?
  rescue StandardError,ScriptError
    false
  end

  # Diagnostic-only: report field identifiers, never values, event scripts,
  # party/inventory/save data or dumped bytes. No attestation criteria changed.
  def self.cache_diff_field(actual,expected,path="event",seen={},depth=0)
    return "depth" if depth>10 || seen.size>400
    return "#{path}.class" unless actual.class==expected.class
    case actual
    when String
      return "#{path}.bytes" unless actual.b==expected.b
      return "#{path}.encoding" unless actual.encoding==expected.encoding || same_native_ascii_encoding?(actual,expected)
      return nil
    when Integer,Float,Symbol,NilClass,TrueClass,FalseClass
      return actual==expected ? nil : "#{path}.value"
    end
    pair=[actual.object_id,expected.object_id]
    return nil if seen[pair]
    seen[pair]=true
    if actual.is_a?(Array)
      return "#{path}.size" unless actual.size==expected.size
      actual.each_with_index do |item,i|
        d=cache_diff_field(item,expected[i],"#{path}[#{i}]",seen,depth+1)
        return d if d
      end
    elsif actual.is_a?(Hash)
      return "#{path}.keys" unless actual.keys==expected.keys
      actual.keys.each_with_index do |key,i|
        d=cache_diff_field(actual[key],expected[key],"#{path}{#{i}}",seen,depth+1)
        return d if d
      end
    else
      av=actual.instance_variables.sort;ev=expected.instance_variables.sort
      return "#{path}.ivars" unless av==ev
      if av.empty?
        return "#{path}.opaque" unless Marshal.dump(actual)==Marshal.dump(expected)
      else
        av.each do |k|
          d=cache_diff_field(actual.instance_variable_get(k),expected.instance_variable_get(k),"#{path}.#{k}",seen,depth+1)
          return d if d
        end
      end
    end
    nil
  rescue StandardError,ScriptError
    "diagnostic_exception"
  end

  def self.cache_conflict_reason(raw_ev,live_ev,live,r,base)
    return "raw_absent_or_class" unless raw_ev.is_a?(RPG::Event)
    return "live_absent_or_class" unless live_ev.is_a?(Game_Event)
    expected=build_candidate(r,base)
    return "expected_builder" unless expected
    reasons=[]
    reasons<<"marker" unless raw_ev.instance_variable_get(:@paldea_l6_cache_contract)==CACHE_CONTRACT
    unless canonical_cache_event?(raw_ev,expected)
      reasons<<"marshal:#{cache_diff_field(raw_ev,expected)||'graph_or_order'}"
    end
    reasons<<"event_alias" unless live_ev.instance_variable_get(:@event).equal?(raw_ev)
    reasons<<"map_alias" unless live_ev.instance_variable_get(:@map).equal?(live)
    reasons<<"event_id" unless live_ev.id==r[2]
    reasons<<"map_id" unless live_ev.map_id==r[1]
    reasons<<"name" unless live_ev.name==raw_ev.name
    reasons<<"position" unless [live_ev.x,live_ev.y]==r[5,2]
    reasons<<"original_position" unless [live_ev.instance_variable_get(:@original_x),live_ev.instance_variable_get(:@original_y)]==r[5,2]
    [:@erased,:@route_erased,:@starting,:@move_route_forcing].each{|k|reasons<<k.to_s if live_ev.instance_variable_get(k)}
    reasons<<"interpreter" unless live_ev.instance_variable_get(:@interpreter).nil?
    reasons.empty? ? "undetermined" : reasons.join(",")
  rescue StandardError,ScriptError
    "diagnostic_exception"
  end

  def self.cache_neighbors_clear?(raw,live,r,base)
    pin,mid,eid,_,_,x,y,ax,ay=r
    raw.events.each do |k,e|
      next if k==eid
      dist=(x-e.x).abs+(y-e.y).abs
      transfer=e.pages.any?{|p|p.list.any?{|c|c.code==201}}
      native_item=e.pages.any?{|p|p.list.any?{|c|[111,355,655].include?(c.code)&&
        c.parameters.any?{|a|a.is_a?(String)&&a.match?(/pbItemBall|pbReceiveItem/)}}}
      return false if e.name==base.event_name(pin) || dist<=1 ||
        (transfer&&dist<=2) || (native_item&&dist<=3) || [e.x,e.y]==[ax,ay]
    end
    live.events.each do |k,e|
      next if k==eid
      return false if [[x,y],[ax,ay]].include?([e.x,e.y])
    end
    true
  rescue StandardError,ScriptError
    false
  end

  # StartGame#load calls metadata update AFTER Game.load_map. Reject any moved
  # or erased override, even false-valued entries, before re-attesting cache.
  def self.metadata_clear?(meta,r)
    k=[r[1],r[2]]
    meta && meta.erasedEvents.is_a?(Hash) && meta.movedEvents.is_a?(Hash) &&
      !meta.erasedEvents.key?(k) && !meta.movedEvents.key?(k)
  rescue StandardError,ScriptError
    false
  end

  def self.page_state?(raw_ev,live_ev,flag)
    page=live_ev.instance_variable_get(:@page)
    expected=raw_ev.pages[flag ? 1 : 0]
    page.equal?(expected) && live_ev.list.equal?(expected.list) &&
      live_ev.trigger==0 && live_ev.instance_variable_get(:@through)==true &&
      live_ev.instance_variable_get(:@character_name)==(flag ? '' : 'Object ball')
  rescue StandardError,ScriptError
    false
  end

  # Cache re-attestation only from trusted post-load wrapper. No event
  # replacement, no bag or flag alteration, no direct save access.
  # The only refresh allowed is visible -> collected if A already true.
  def self.recover_cached(live,r,base,flag,meta,owner,access,registered,scope,scope_now)
    return [:UNTRUSTED,nil] unless scope && scope.equal?(scope_now) &&
      owner.call(live) && access.call(r[1]) && !registered && !base.current_row(r[1],r[2]) &&
      metadata_clear?(meta,r)
    raw=live.instance_variable_get(:@map)
    return [:GEOMETRY,nil] unless floor?(live,raw,r) && cache_neighbors_clear?(raw,live,r,base)
    re=raw.events[r[2]]; ev=live.events[r[2]]
    return [:ABSENT,nil] unless re || ev
    unless cache_payload?(re,ev,live,r,base)
      begin
        reason=cache_conflict_reason(re,ev,live,r,base)
        Paldea02.note("L6_CACHE_DIAG pin=#{r[0]} map=#{r[1]} event=#{r[2]} reasons=#{reason}")
      rescue StandardError,ScriptError
      end
      return [:CONFLICT,nil]
    end
    if flag
      if page_state?(re,ev,false)
        # Native refresh selects inert self-switch-A page. No flag writes.
        ev.refresh
      end
      return [:CONFLICT_PAGE,nil] unless page_state?(re,ev,true)
      return [:KEEP_COLLECTED,[raw,live,r[2],re,ev].freeze]
    end
    # An unflagged, disappeared page is inconsistent: never revive.
    return [:CONFLICT_PAGE,nil] unless page_state?(re,ev,false)
    [:RECOVER_UNCOLLECTED,[raw,live,r[2],re,ev].freeze]
  rescue StandardError,ScriptError
    [:EXCEPTION,nil]
  end

  def self.publish!(live,r,candidate,still_valid,make_live)
    raw=live.instance_variable_get(:@map); eid=r[2]
    return nil unless candidate && still_valid.call
    ev=nil; attempted_raw=attempted_live=false; committed=false; old_refresh=live.need_refresh
    begin
      ev=make_live.call(r[1],candidate,live)
      return nil unless ev && ev.id==eid && ev.map_id==r[1] &&
        ev.instance_variable_get(:@event).equal?(candidate) && [ev.x,ev.y]==r[5,2] &&
        ev.name==candidate.name && still_valid.call &&
        !raw.events.key?(eid) && !live.events.key?(eid)
      attempted_raw=true; raw.events[eid]=candidate
      attempted_live=true; live.events[eid]=ev
      live.need_refresh=true
      committed=raw.events[eid].equal?(candidate) && live.events[eid].equal?(ev)
      committed ? [raw,live,eid,candidate,ev].freeze : nil
    ensure
      unless committed
        raw.events.delete(eid) if attempted_raw && raw.events[eid].equal?(candidate)
        live.events.delete(eid) if attempted_live && live.events[eid].equal?(ev)
        live.need_refresh=old_refresh if attempted_live
      end
    end
  rescue StandardError,ScriptError
    nil
  end

  # Rollback removes only objects inserted by this process, never flags or bag.
  def self.rollback_pair!(receipt)
    raw,live,eid,candidate,ev=receipt
    return false unless live.instance_variable_get(:@map).equal?(raw) &&
      raw.events[eid].equal?(candidate) && live.events[eid].equal?(ev)
    raw.events.delete(eid); live.events.delete(eid); live.need_refresh=true
    true
  rescue StandardError,ScriptError
    false
  end

  def self.approach?(live,event,player,r)
    return false unless live.events[r[2]].equal?(event) &&
      event.trigger==0 && [event.x,event.y]==r[5,2]
    return player.map_id==live.map_id if [player.x,player.y]==r[5,2]
    return false unless [player.x,player.y]==r[7,2]
    d=DIR[player.direction]
    d && [player.x+d[0],player.y+d[1]]==r[5,2]
  rescue StandardError,ScriptError
    false
  end

  # Native bag transaction: no pbReceiveItem double-award, no save calls,
  # no blanket clearing flags. Only undo a switch written in this transaction.
  def self.collect!(bag,switches,r,data,still_current)
    return false unless valid_item?(data,r)
    commit_pickup!(bag,switches,r,data,still_current)
  end

  def self.commit_pickup!(bag,switches,r,data,still_current)
    flag=[r[1],r[2],'A']; item,qty=r[3,2]
    return false if switches[flag] || !still_current.call || !bag.can_add?(item,qty)
    pocket=bag.pockets.fetch(data.pocket); before=bag.quantity(item)
    snapshot=pocket.map{|e|e && e.dup}
    committed=false; flag_attempt=false
    begin
      if bag.add_all(item,qty) && bag.quantity(item)==before+qty && still_current.call && !switches[flag]
        flag_attempt=true; switches[flag]=true
        committed=!!switches[flag]
      end
    ensure
      unless committed
        pocket.replace(snapshot)
        switches[flag]=false if flag_attempt && switches[flag]
      end
    end
    committed
  rescue StandardError,ScriptError
    false
  end

  # Future wrapper shape only. On Game_Map#setup, factory.getMap can create a
  # local map before pushing it into maps. Never adopt these unowned scratch maps:
  # retry on getMap post-super if add=true and on load_map post-super.
  module LastSetup
    def setup(*args,&block)
      result=super
      PaldeaL6TwoPilot.after_setup(self)
      result
    end
  end
  module LastLoad
    def load_map(*args,&block)
      result=super
      token=Object.new
      previous=Thread.current[PaldeaL6TwoPilot::LOAD_SCOPE]
      Thread.current[PaldeaL6TwoPilot::LOAD_SCOPE]=token
      begin
        PaldeaL6TwoPilot.after_load(token)
      ensure
        Thread.current[PaldeaL6TwoPilot::LOAD_SCOPE]=previous
      end
      result
    end
  end
  module LastGetMap
    def getMap(id,add=true)
      result=super
      PaldeaL6TwoPilot.after_setup(result) if add
      result
    end
  end
  module FrontPickup
    def over_trigger?
      if PaldeaL6TwoPilot.front_sprite?(self)
        p = $game_player
        return !!(p && p.map_id == map_id && p.x == x && p.y == y)
      end
      super
    end
  end
  # The installer proves a full preimage and postimage. Runtime additionally
  # removes the exact inserted block and verifies the original boot digest.
  # This avoids a cyclic hash (boot hashes module; module checks old boot).
  def self.payload_block(module_sha,urban_sha,natural_sha,wide_sha,legacy_sha,annex_sha,audio_sha,mine_sha,shape_sha,surf_sha,nl="\n")
    return nil unless [module_sha,urban_sha,natural_sha,wide_sha,legacy_sha,annex_sha,audio_sha,mine_sha,shape_sha,surf_sha].all?{|v|v.is_a?(String) && v.match?(/\A[0-9a-f]{64}\z/)}
    block = [
      '# BEGIN PALDEA_L6_TWO_PILOT_QA_V3',
      'if defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned?',
      '  begin',
      '    l6_two_pilot="Data/blue-paldea-integrated-qa/PaldeaL6TwoPilotQA.rb"',
      "    PaldeaAndroidDisposableProfile.verify!(l6_two_pilot,\"#{module_sha}\",BlueMapIDKalosStartSeal.crypto,64000)",
      '    load l6_two_pilot',
      "    raise \"L6 two-pilot not bound\" unless PaldeaL6TwoPilot.bind!(BlueMapIDKalosStartSeal.crypto,\"#{module_sha}\",\"#{urban_sha}\",\"#{natural_sha}\",\"#{wide_sha}\",\"#{legacy_sha}\",\"#{annex_sha}\",\"#{audio_sha}\",\"#{mine_sha}\",\"#{shape_sha}\",\"#{surf_sha}\")",
      '    Paldea02.note("PALDEA_L6_TWO_PILOT_BOUND")',
      '  rescue StandardError,ScriptError=>e',
      '    Paldea02.fail_at("PALDEA_L6_TWO_PILOT_SKIPPED",e)',
      '  end',
      'end',
      '# END PALDEA_L6_TWO_PILOT_QA_V3',
      ''
    ].join("\n")+"\n"
    block.gsub("\n",nl)
  end

  # Urban runs after L6 and pins L6's module SHA, so embed its actual SHA
  # only in the boot invocation, not in the L6 module. Both are independently
  # pinned in the external transaction manifest.
  def self.urban_block(urban_sha,nl="\n")
    return nil unless urban_sha.is_a?(String) && urban_sha.match?(/\A[0-9a-f]{64}\z/)
    block=[
      '# BEGIN PALDEA_WILD_URBAN_QA',
      'if defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned?',
      '  begin',
      "    PaldeaAndroidDisposableProfile.verify!(\"#{URBAN_PATH}\",\"#{urban_sha}\",BlueMapIDKalosStartSeal.crypto,100000)",
      "    load \"#{URBAN_PATH}\"",
      '    raise "Wild urban not bound" unless PaldeaWildUrbanOutskirtsQA.bind!(BlueMapIDKalosStartSeal.crypto,approved_copy:true)',
      '    Paldea02.note("PALDEA_WILD_URBAN_BOUND")',
      '  rescue StandardError,ScriptError=>e',
      '    Paldea02.fail_at("PALDEA_WILD_URBAN_SKIPPED",e)',
      '  end',
      'end',
      '# END PALDEA_WILD_URBAN_QA',
      ''
    ].join("\n")+"\n"
    block.gsub("\n",nl)
  end

  def self.wide_block(kind,digest,nl="\n")
    return nil unless digest.is_a?(String) && digest.match?(/\A[0-9a-f]{64}\z/)
    path,mod,tag = if kind==:natural
      [NATURAL_WIDE_PATH,"PaldeaWildNaturalWideQA","PALDEA_NATURAL_WIDE_QA"]
    elsif kind==:urban
      [URBAN_WIDE_PATH,"PaldeaWildUrbanWideQA","PALDEA_URBAN_WIDE_QA"]
    elsif kind==:legacy
      [LEGACY_WIDE_PATH,"PaldeaWildLegacyWestWideQA","PALDEA_LEGACY_WIDE_QA"]
    elsif kind==:annex
      [ANNEX_WIDE_PATH,"PaldeaWildAnnexWideQA","PALDEA_ANNEX_WIDE_QA"]
    elsif kind==:mine
      [MINE_WIDE_PATH,"PaldeaWildEastThreeMineQA","PALDEA_EAST3_MINE_QA"]
    elsif kind==:sul3
      [SHAPE_PATH,"PaldeaWildSul3CompositeShapeQA","PALDEA_SUL3_COMPOSITE_SHAPE_QA"]
    elsif kind==:surf
      [SURF_PATH,"PaldeaLeste2CanalSurfQA","PALDEA_LESTE2_CANAL_SURF_QA"]
    elsif kind==:audio
      [AUDIO_WIDE_PATH,"PaldeaQAWildProvinceAudio","PALDEA_WILD_PROVINCE_AUDIO_QA"]
    else
      return nil
    end
    block=[
      "# BEGIN #{tag}",
      'if defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned?',
      '  begin',
      "    PaldeaAndroidDisposableProfile.verify!(\"#{path}\",\"#{digest}\",BlueMapIDKalosStartSeal.crypto,160000)",
      "    load \"#{path}\"",
      "    raise \"#{tag} not bound\" unless #{mod}.bind!(BlueMapIDKalosStartSeal.crypto,approved_copy:true)",
      "    Paldea02.note(\"#{tag}_BOOT_BOUND\")",
      '  rescue StandardError,ScriptError=>e',
      "    Paldea02.fail_at(\"#{tag}_BOOT_SKIPPED\",e)",
      '  end',
      'end',
      "# END #{tag}",
      ''
    ].join("\n")+"\n"
    block.gsub("\n",nl)
  end

  def self.boot_projection(boot,module_sha,urban_sha,natural_sha,wide_sha,legacy_sha,annex_sha,audio_sha,mine_sha,shape_sha,surf_sha)
    nl=boot.include?("\r\n") ? "\r\n" : "\n"
    blocks=[payload_block(module_sha,urban_sha,natural_sha,wide_sha,legacy_sha,annex_sha,audio_sha,mine_sha,shape_sha,surf_sha,nl),
      urban_block(urban_sha,nl),wide_block(:natural,natural_sha,nl),wide_block(:urban,wide_sha,nl),wide_block(:legacy,legacy_sha,nl),wide_block(:annex,annex_sha,nl),wide_block(:mine,mine_sha,nl),wide_block(:sul3,shape_sha,nl),wide_block(:audio,audio_sha,nl),wide_block(:surf,surf_sha,nl)]
    anchor=ANCHOR.gsub("\n",nl)
    return nil unless blocks.all?{|v|v && boot.scan(v).length==1} &&
      boot.scan(anchor).length==1 && boot.include?(blocks.join+anchor)
    boot.sub(blocks.join,'')
  rescue StandardError,ScriptError
    nil
  end

  def self.reviewed_preflight?(crypto,module_sha,urban_sha,natural_sha,wide_sha,legacy_sha,annex_sha,audio_sha,mine_sha,shape_sha,surf_sha)
    return false unless module_sha.is_a?(String) && module_sha.match?(/\A[0-9a-f]{64}\z/) &&
      defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      File.realpath(".")==ROOT && PaldeaGroundItemsR16QA.owned? &&
      Paldea02::PREFIX==PREFIX && PaldeaGroundItemsR16QA.instance_variable_get(:@approved).is_a?(Hash)
    return false unless File.size(BOOT_PATH)<300_000 && File.size(MODULE_PATH)<64_000 && File.size(URBAN_PATH)<100_000 &&
      crypto.sha256(File.binread(MODULE_PATH))==module_sha && crypto.sha256(File.binread(URBAN_PATH))==urban_sha &&
      File.size(NATURAL_WIDE_PATH)<160_000 && File.size(URBAN_WIDE_PATH)<160_000 &&
      crypto.sha256(File.binread(NATURAL_WIDE_PATH))==natural_sha && crypto.sha256(File.binread(URBAN_WIDE_PATH))==wide_sha &&
      File.size(LEGACY_WIDE_PATH)<160_000 && File.size(ANNEX_WIDE_PATH)<160_000 &&
      crypto.sha256(File.binread(LEGACY_WIDE_PATH))==legacy_sha && crypto.sha256(File.binread(ANNEX_WIDE_PATH))==annex_sha &&
      File.size(AUDIO_WIDE_PATH)<160_000 && crypto.sha256(File.binread(AUDIO_WIDE_PATH))==audio_sha &&
      File.size(MINE_WIDE_PATH)<160_000 && crypto.sha256(File.binread(MINE_WIDE_PATH))==mine_sha &&
      File.size(SHAPE_PATH)<160_000 && crypto.sha256(File.binread(SHAPE_PATH))==shape_sha &&
      File.size(SURF_PATH)<160_000 && crypto.sha256(File.binread(SURF_PATH))==surf_sha
    old_boot=boot_projection(File.binread(BOOT_PATH),module_sha,urban_sha,natural_sha,wide_sha,legacy_sha,annex_sha,audio_sha,mine_sha,shape_sha,surf_sha)
    return false unless old_boot && crypto.sha256(old_boot)==BOOT_PREIMAGE
    verify=proc do |path,sha|
      if path=="Game.ini"
        File.size(path)<1024 && crypto.sha256(File.binread(path))==sha
      else
        PaldeaAndroidDisposableProfile.verify!(path,sha,crypto,16_000_000)
        true
      end
    end
    return false unless pinned?(verify)
    return false unless verify.call(V14_ROWS_PATH,V14_ROWS_SHA)==true
    load V14_ROWS_PATH unless const_defined?(:EXTENSION_ROWS,false)
    return false unless extension_rows_valid?
    @extension_pins=extension_pins(verify)
    # Native active? requires earlier verification of all 473 resources.
    return false unless BluePocoPaldeaNative.active?(8034) &&
      BluePocoPaldeaNative::SLOT[8034]==305 && BluePocoPaldeaNative.dimensions(8034)==[116,50] &&
      [8092,8093].all?{|m|PaldeaL5ExpansionQA.active?(m) && PaldeaL5ExpansionQA.locally_ready?(m)}
    return false unless centers_ready? && wild_ready? && balance_ready? && rows_valid? &&
      ALL_ROWS.none?{|r|reserved?(r)} &&
      Game_Map.method_defined?(:setup) && Game.respond_to?(:load_map) &&
      PokemonMapFactory.method_defined?(:getMap) && Game_Event.method_defined?(:over_trigger?)
    true
  rescue StandardError,ScriptError
    false
  end

  # Concrete hook registration; loading this file alone remains inert. The
  # last boot block is the only accepted entry, verified by boot projection.
  def self.register_wrappers!(pairs)
    return false unless pairs.length==4 && pairs.map(&:first).uniq.length==4
    pairs.each do |klass,mod|
      klass.prepend(mod) unless klass.ancestors.include?(mod)
      return false unless klass.ancestors.first.equal?(mod)
    end
    true
  rescue StandardError,ScriptError
    false
  end

  def self.bind!(crypto,module_sha,urban_sha,natural_sha,wide_sha,legacy_sha,annex_sha,audio_sha,mine_sha,shape_sha,surf_sha)
    return false if @authorized
    @authorized=false
    return false unless reviewed_preflight?(crypto,module_sha,urban_sha,natural_sha,wide_sha,legacy_sha,annex_sha,audio_sha,mine_sha,shape_sha,surf_sha)
    pairs=[[Game_Map,LastSetup],[Game.singleton_class,LastLoad],
      [PokemonMapFactory,LastGetMap],[Game_Event,FrontPickup]]
    return false unless register_wrappers!(pairs)
    # A partial registration cannot be undone with Ruby prepend. All wrappers
    # are inert until this single flag; rollback files + restart unloads them.
    setup_v14_aliases(crypto)
    begin
      ids=defined?(PaldeaL6ConsumableAliasesV14) ?
        PaldeaL6ConsumableAliasesV14::IDS.values.select{|id|alias_ready?(id)} : []
      Paldea02.note("L6_ALIAS_READY count=#{ids.size} verified=#{ids.map(&:to_s).sort.join(',')}")
    rescue StandardError,ScriptError
      # Diagnostic failure cannot alter the binding.
    end
    @authorized=true
  rescue StandardError,ScriptError
    @authorized=false
    false
  end

  def self.ordered_chain?(ancestors,expected)
    return false unless expected.uniq.length==expected.length && expected.all?{|m|ancestors.include?(m)}
    positions=expected.map{|m|ancestors.index(m)}
    positions==positions.sort
  rescue StandardError,ScriptError
    false
  end

  # All modules' exact hashes are pinned by the current boot and REQUIRED.
  # Validate their actual successful bind flags and predecessor ordering.
  def self.centers_ready?
    modules=[PaldeaRemainingHubsCentersQA,PaldeaFiveTownCentersQA,PaldeaThreeCentersQA,PaldeaGlaseadoCenterQA]
    return false unless modules.all?{|m|m.instance_variable_get(:@ready)==true &&
      m.adapter_ready?(m.instance_variable_get(:@center))}
    return false unless PaldeaNorte3Bridge15QA.instance_variable_get(:@ready)==true &&
      PaldeaRouteTrainerR18QA.instance_variable_get(:@ready)==true &&
      PaldeaRouteTrainerR18QA.instance_variable_get(:@after_terrain_bound)==true &&
      PaldeaL5ExpansionQA.instance_variable_get(:@ready)==true &&
      PaldeaUrbanNaturalGroundAtlasQARev1.instance_variable_get(:@enabled)==true
    chain=modules.map{|m|m.const_get(:Cached)}+
      [PaldeaNorte3Bridge15QA::CachedMap,PaldeaUrbanNaturalGroundAtlasQARev1::CachedMap,
        PaldeaRouteTrainerR18QA::ReloadAfterTerrain,PaldeaGroundItemsR16QA::SavedMap]
    ancestors=Game.singleton_class.ancestors
    ancestors.first.equal?(chain.first) && ordered_chain?(ancestors,chain) &&
      ordered_chain?(Game_Map.ancestors,[PaldeaUrbanNaturalGroundAtlasQARev1::AfterSetup,PaldeaL5ExpansionQA::Engine]) &&
      Game_Event.ancestors.include?(PaldeaGroundItemsR16QA::FrontPickup) &&
      Game_Event.ancestors.include?(PaldeaL5ExpansionQA::GateFacing)
  rescue StandardError,ScriptError
    false
  end

  # The wild route pilot has three hooks, none in the map-load chain.
  # Require its actual successful bind and all three exact ancestor owners.
  def self.wild_ready?
    PaldeaWildNaturalRoutesPilotQA.ready? &&
      PaldeaWildNaturalRoutesExtensionQA.instance_variable_get(:@bound)==true &&
      PaldeaWildNaturalRoutesExtensionQA::DATA.keys.sort==[8012,8013,8014,8019,8020,8021,8022,8023,8024,8025,8028,8038] &&
      PaldeaWildNaturalRoutesPilotQA.instance_variable_get(:@zones).is_a?(Hash) &&
      PaldeaWildNaturalRoutesPilotQA.instance_variable_get(:@zones).frozen? &&
      PaldeaWildNaturalRoutesPilotQA.instance_variable_get(:@zones).keys.sort==[8012,8013,8014,8019,8020,8021,8022,8023,8024,8025,8026,8028,8038,8040] &&
      BluePaldeaHabitat.singleton_class.ancestors.first.equal?(PaldeaWildNaturalRoutesPilotQA::HabitatScope) &&
      Game_Player.ancestors.first.equal?(PaldeaWildNaturalRoutesPilotQA::PlayerStep) &&
      Object.ancestors.first.equal?(PaldeaWildNaturalRoutesPilotQA::StepBattle) &&
      !PaldeaWildNaturalRoutesPilotQA::StepBattle.instance_methods(false).include?(:load_map) &&
      !PaldeaWildNaturalRoutesPilotQA::StepBattle.private_instance_methods(false).include?(:load_map)
  rescue StandardError,ScriptError
    false
  end

  def self.balance_ready?
    PaldeaL5NativeTrainerBalanceQA.instance_variable_get(:@ready)==true &&
      PaldeaGymAssistantNativeBalanceQA.instance_variable_get(:@ready)==true &&
      PaldeaAndroidGymDuel.singleton_class.ancestors.first.equal?(PaldeaGymAssistantNativeBalanceQA::Play) &&
      ordered_chain?(PaldeaAndroidGymDuel.singleton_class.ancestors,
        [PaldeaGymAssistantNativeBalanceQA::Play,PaldeaL5NativeTrainerBalanceQA::Play]) &&
      PaldeaStarGuardNativeBalanceQA.instance_variable_get(:@ready)==true &&
      PaldeaStarfallBattles.singleton_class.ancestors.first.equal?(PaldeaStarGuardNativeBalanceQA::Native) &&
      PaldeaKofuExactDuel.singleton_class.ancestors.first.equal?(PaldeaStarGuardNativeBalanceQA::KofuRun)
  rescue StandardError,ScriptError
    false
  end

  def self.owner?(live)
    @authorized==true && defined?(PaldeaGroundItemsR16QA) &&
      PaldeaGroundItemsR16QA.owned? && Paldea02::PREFIX==PREFIX &&
      File.realpath(".")==ROOT && factory_owns?($map_factory,live)
  rescue StandardError,ScriptError
    false
  end

  def self.access?(mid)
    $PokemonGlobal && defined?(PaldeaTreasureHunt) && PaldeaTreasureHunt.briefed?($PokemonGlobal) &&
      PaldeaGroundItemsR16QA.edition?('Scarlet') &&
      PaldeaGroundItemsR16QA.story_ready_for_pickup?(mid) &&
      if mid==8034
        BluePocoPaldeaNative.active?(mid) && BluePocoPaldeaNative.dimensions(mid)==[116,50] &&
          BluePocoPaldeaNative::SLOT[mid]==305
      elsif mid==8092
        PaldeaL5ExpansionQA.owned_clone? && PaldeaL5ExpansionQA.active?(mid) &&
          PaldeaL5ExpansionQA.locally_ready?(mid) &&
          PaldeaL5ExpansionQA::GATES.any?{|g|g[0,10]==[8092,1,19,1,19,2,8013,10,47,8]}
      elsif mid==8093
        PaldeaL5ExpansionQA.owned_clone? && PaldeaL5ExpansionQA.active?(mid) &&
          PaldeaL5ExpansionQA.locally_ready?(mid) &&
          PaldeaL5ExpansionQA::GATES.include?([8014,9851,31,38,31,37,8093,20,2,2,false,:treasure_hunt,:dry]) &&
          PaldeaL5ExpansionQA::GATES.include?([8093,1,20,1,20,2,8014,31,37,8,true,:none,:dry])
      else
        extension_access?(mid)
      end
  rescue StandardError,ScriptError
    false
  end

  def self.reserved?(r)
    base=PaldeaGroundItemsR16QA
    known=base::REGISTRY
    return true if known.key?(r[0]) || known.values.any?{|v|v[1]==r[2]}
    approved=base.instance_variable_get(:@approved)
    return true unless approved.is_a?(Hash)
    approved.values.any?{|rs|rs.key?(r[2]) || rs.values.any?{|v|v[0]==r[0]}}
  rescue StandardError,ScriptError
    true
  end

  def self.prune_extension_receipts!
    return unless @receipts && $map_factory && $map_factory.maps.is_a?(Array)
    owners=$map_factory.maps
    @receipts.delete_if do |key,receipt|
      EXTENSION_BY_EVENT.key?(key) && owners.none?{|map|map.equal?(receipt[1])}
    end
  end

  def self.after_setup(live)
    return false unless live && @authorized==true && $game_self_switches
    prune_extension_receipts! if factory_owns?($map_factory,live)
    results=rows_for(live.map_id).map{|row|after_setup_row(live,row)}
    results.any?
  rescue StandardError,ScriptError
    false
  end

  def self.after_setup_row(live,r)
    return false unless live && @authorized==true && $game_self_switches &&
      row_for(live.map_id,r[2]).equal?(r) && owner?(live) && access?(r[1]) &&
      metadata_clear?($PokemonMap,r)
    raw=live.instance_variable_get(:@map)
    f=[r[1],r[2],'A']; base=PaldeaGroundItemsR16QA
    @receipts||={}
    prev=@receipts[row_key(r)]
    return true if prev && prev[0].equal?(raw) && prev[1].equal?(live) &&
      raw.events[r[2]].equal?(prev[3]) && live.events[r[2]].equal?(prev[4])
    # Existing cached objects from prior processes are not silently adopted.
    # Flagged rows need no new event; the saved collected flag stays intact.
    item_data=GameData::Item.try_get(r[3])
    good=proc{owner?(live) && access?(r[1]) && floor?(live,raw,r) &&
      extension_clear?(live,r) && row_item?(item_data,r) &&
      clean?(raw,live,r,base,!!$game_self_switches[f],reserved?(r))}
    return false unless good.call
    candidate = if r[15]
      stage_machine(live,r,base,!!$game_self_switches[f],reserved?(r),item_data)
    else
      stage(live,r,base,!!$game_self_switches[f],reserved?(r),
        method(:owner?),method(:access?),item_data)
    end
    receipt=publish!(live,r,candidate,good,proc{|m,e,l|Game_Event.new(m,e,l)})
    if receipt
      @receipts[row_key(r)]=receipt
      Paldea02.note("L6_TWO_PILOT_BOUND pin=#{r[0]} map=#{r[1]} event=#{r[2]}")
    end
    !!receipt
  rescue StandardError,ScriptError
    false
  end

  def self.after_load(token)
    return false unless @authorized==true && token && token.equal?(Thread.current[LOAD_SCOPE]) &&
      $map_factory && $map_factory.maps.is_a?(Array) && $game_self_switches &&
      factory_owns?($map_factory,$game_map)
    @receipts||={}
    prune_extension_receipts!
    $map_factory.maps.each do |m|
      next unless m && factory_owns?($map_factory,m)
      rows_for(m.map_id).each do |r|
        if extension_row?(r)
          @receipts.delete(row_key(r))
          next unless extension_clear?(m,r) && row_item?(GameData::Item.try_get(r[3]),r)
        end
        flag=!!$game_self_switches[[r[1],r[2],'A']]
        state,receipt=recover_cached(m,r,PaldeaGroundItemsR16QA,flag,$PokemonMap,
          method(:owner?),method(:access?),reserved?(r),token,Thread.current[LOAD_SCOPE])
        if receipt
          @receipts[row_key(r)]=receipt
          Paldea02.note("L6_TWO_PILOT_CACHE pin=#{r[0]} state=#{state}")
        elsif state==:ABSENT
          after_setup_row(m,r)
        else
          Paldea02.note("L6_TWO_PILOT_CACHE_RETAIN pin=#{r[0]} state=#{state}")
        end
      end
    end
    true
  rescue StandardError,ScriptError
    false
  end

  def self.front_sprite?(event)
    return false unless @authorized==true && @receipts && event
    receipt=@receipts[[event.map_id,event.id]]
    receipt && receipt[4].equal?(event) && owner?(receipt[1]) &&
      event.trigger==0 && event.instance_variable_get(:@through) &&
      event.instance_variable_get(:@character_name)==PaldeaGroundItemsR16QA::GRAPHIC
  rescue StandardError,ScriptError
    false
  end

  def self.pickup(eid,event)
    live=$game_map; player=$game_player; temp=$game_temp; bag=$bag; switches=$game_self_switches
    return false unless @authorized==true && live && player && temp && bag && switches &&
      !temp.in_battle && !temp.player_transferring && !Thread.current[:paldea_l6_two_pilot_busy]
    r=row_for(live.map_id,eid); rec=@receipts && r && @receipts[row_key(r)]
    return false unless r && eid==r[2] && rec && rec[1].equal?(live) && rec[4].equal?(event)
    item=GameData::Item.try_get(r[3])
    still=proc{owner?(live) && access?(r[1]) && !reserved?(r) && floor?(live,rec[0],r) &&
      extension_clear?(live,r) && row_item?(item,r) &&
      $game_map.equal?(live) && $game_player.equal?(player) && $bag.equal?(bag) &&
      $game_self_switches.equal?(switches) && !temp.in_battle && !temp.player_transferring &&
      metadata_clear?($PokemonMap,r) && rec[0].events[eid].equal?(rec[3]) &&
      cache_payload?(rec[3],event,live,r,PaldeaGroundItemsR16QA) &&
      page_state?(rec[3],event,false) && front_sprite?(event) && approach?(live,event,player,r)}
    return false unless still.call
    Thread.current[:paldea_l6_two_pilot_busy]=true
    begin
      collected = if r[15]
        collect_machine!(bag,switches,r,item,still)
      else
        collect!(bag,switches,r,item,still)
      end
      return false unless collected
      live.need_refresh=true
      Paldea02.note("L6_TWO_PILOT_PICKUP pin=#{r[0]} item=#{r[3]} qty=#{r[4]}")
      begin
        label={DIREHIT:"Dire Hit",FRESHWATER:"Fresh Water",SODAPOP:"Soda Pop",
          ENERGYPOWDER:"Energy Powder",ENERGYROOT:"Energy Root",REVIVE:"Revive",POTION:"Potion"}.fetch(r[3]) { item.name }
        pbMessage("Voce encontrou #{r[4]} x #{label}!".dup)
      rescue StandardError,ScriptError
      end
      true
    ensure
      Thread.current[:paldea_l6_two_pilot_busy]=nil
    end
  rescue StandardError,ScriptError
    false
  end
end
