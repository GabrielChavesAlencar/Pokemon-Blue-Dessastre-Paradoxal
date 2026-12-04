# FIPS 180-4 fixed-width SHA-1 and SHA-256 for the owned Hoenn native witness.
# mkxp-z's embedded Ruby on the hosted Windows runner has Digest but not
# Digest::SHA256. These helpers are local to QA and never patch stdlib/production.
module BlueMapIDHoennCandidateDigests
  MASK = 0xffffffff
  SHA1_IV = %w[67452301 efcdab89 98badcfe 10325476 c3d2e1f0].map { |word| word.to_i(16) }.freeze
  SHA1_K = %w[5a827999 6ed9eba1 8f1bbcdc ca62c1d6].map { |word| word.to_i(16) }.freeze
  SHA256_IV = %w[6a09e667 bb67ae85 3c6ef372 a54ff53a 510e527f 9b05688c 1f83d9ab 5be0cd19].map { |word| word.to_i(16) }.freeze
  SHA256_K = %w[
    428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5
    d807aa98 12835b01 243185be 550c7dc3 72be5d74 80deb1fe 9bdc06a7 c19bf174
    e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa 5cb0a9dc 76f988da
    983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967
    27b70a85 2e1b2138 4d2c6dfc 53380d13 650a7354 766a0abb 81c2c92e 92722c85
    a2bfe8a1 a81a664b c24b8b70 c76c51a3 d192e819 d6990624 f40e3585 106aa070
    19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f 682e6ff3
    748f82ee 78a5636f 84c87814 8cc70208 90befffa a4506ceb bef9a3f7 c67178f2
  ].map { |word| word.to_i(16) }.freeze

  def self.blocks(bytes)
    n = bytes.bytesize
    bits = 8 * n
    data = bytes.b + "\x80".b + "\x00".b * ((55 - n) % 64) + [bits >> 32, bits & MASK].pack("N2")
    (0...data.bytesize).step(64) { |offset| yield data.byteslice(offset,64).unpack("N16") }
  end

  def self.rotl(x,n)
    ((x << n) | (x >> (32-n))) & MASK
  end

  def self.rotr(x,n)
    (x >> n) | ((x << (32-n)) & MASK)
  end

  def self.sha1(bytes)
    state = SHA1_IV.dup
    blocks(bytes) do |w|
      (16...80).each { |i| w << rotl(w[i-3] ^ w[i-8] ^ w[i-14] ^ w[i-16],1) }
      a,b,c,d,e = state
      80.times do |i|
        round = i / 20
        f = case round
            when 0 then (b & c) ^ (~b & d)
            when 2 then (b & c) ^ (b & d) ^ (c & d)
            else b ^ c ^ d
            end
        t = (rotl(a,5) + f + e + SHA1_K[round] + w[i]) & MASK
        a,b,c,d,e = t,a,rotl(b,30),c,d
      end
      state = state.zip([a,b,c,d,e]).map { |old,word| (old + word) & MASK }
    end
    state.pack("N*").unpack1("H*")
  end

  def self.sha256(bytes)
    state = SHA256_IV.dup
    blocks(bytes) do |w|
      (16...64).each do |i|
        x,y = w[i-15],w[i-2]
        sigma0 = rotr(x,7) ^ rotr(x,18) ^ (x >> 3)
        sigma1 = rotr(y,17) ^ rotr(y,19) ^ (y >> 10)
        w << ((w[i-16] + sigma0 + w[i-7] + sigma1) & MASK)
      end
      a,b,c,d,e,f,g,h = state
      64.times do |i|
        s1 = rotr(e,6) ^ rotr(e,11) ^ rotr(e,25)
        ch = (e & f) ^ (~e & g)
        t1 = (h + s1 + ch + SHA256_K[i] + w[i]) & MASK
        s0 = rotr(a,2) ^ rotr(a,13) ^ rotr(a,22)
        maj = (a & b) ^ (a & c) ^ (b & c)
        t2 = (s0 + maj) & MASK
        a,b,c,d,e,f,g,h = (t1+t2)&MASK,a,b,c,(d+t1)&MASK,e,f,g
      end
      state = state.zip([a,b,c,d,e,f,g,h]).map { |old,word| (old + word) & MASK }
    end
    state.pack("N*").unpack1("H*")
  end

  def self.self_test!
    vectors = [
      ["".b, "da39a3ee5e6b4b0d3255bfef95601890afd80709",
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"],
      ["abc".b, "a9993e364706816aba3e25717850c26c9cd0d89d",
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"],
      ["abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq".b,
        "84983e441c3bd26ebaae4aa1f95129e5e54670f1", "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"]
    ]
    vectors.each do |bytes,s1,s256|
      raise "Hoenn QA SHA-1 self-test failed" unless sha1(bytes) == s1
      raise "Hoenn QA SHA-256 self-test failed" unless sha256(bytes) == s256
    end
    true
  end
end

if $PROGRAM_NAME == __FILE__ && ARGV == ["--self-test"]
  BlueMapIDHoennCandidateDigests.self_test!
  puts "MAPID_HOENN_NATIVE_DIGEST_VECTORS_OK"
end
