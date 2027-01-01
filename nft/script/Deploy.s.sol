// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import {Script, console} from "forge-std/Script.sol";
import {SlijepaProbaPrimjerci} from "../src/SlijepaProbaPrimjerci.sol";

/// @notice Deploy samo na lokalni anvil (31337) ili Base Sepolia (84532).
contract Deploy is Script {
    uint256 internal constant ANVIL = 31337;
    uint256 internal constant BASE_SEPOLIA = 84532;

    error UnsupportedChain(uint256 chainId);

    function run() external returns (SlijepaProbaPrimjerci nft) {
        checkChain(block.chainid);
        address owner = vm.envOr("NFT_OWNER", msg.sender);
        uint256 maxSupply = vm.envOr("NFT_MAX_SUPPLY", uint256(100));
        address receiver = vm.envOr("NFT_ROYALTY_RECEIVER", address(0));
        uint96 bps = uint96(vm.envOr("NFT_ROYALTY_BPS", uint256(0)));
        vm.startBroadcast();
        nft = new SlijepaProbaPrimjerci(owner, maxSupply, receiver, bps);
        vm.stopBroadcast();
        console.log("SlijepaProbaPrimjerci:", address(nft));
    }

    function checkChain(uint256 chainId) public pure {
        if (chainId != ANVIL && chainId != BASE_SEPOLIA) revert UnsupportedChain(chainId);
    }
}
